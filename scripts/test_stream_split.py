"""Regression tests for the local Stream Load preparation helper."""
import csv
import hashlib
import json
import runpy
import tempfile
import unittest
from pathlib import Path


split = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                          "plugins/data-platform/skills/doris-imports/scripts/split_stream.py"))["split"]


class StreamSplitTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.src = Path(work.name) / "source"
        self.out = Path(work.name) / "out"

    def check_files(self, header, rows):
        result = json.loads((self.out / "manifest.json").read_text())
        files = result["files"]
        self.assertEqual(len(files), len(rows))
        self.assertEqual(len(set(f["idempotencyKey"] for f in files)), len(files))
        for record, raw in zip(files, rows):
            self.assertEqual((self.out / record["name"]).read_bytes(), raw)
            self.assertEqual(record["expectedBytes"], len(raw))
            self.assertEqual(record["expectedSha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(record["records"], 1)
        self.assertEqual(header + b"".join(rows), self.src.read_bytes())
        self.assertEqual(result["sourceSha256"], hashlib.sha256(self.src.read_bytes()).hexdigest())
        return files

    def test_csv_preserves_multiline_utf8_crlf_and_quoted_fields(self):
        header = b"number,text\r\n"
        rows = ['1,"中文,\r\n""x"""\r\n'.encode(), b'2,"other"\r\n', b'3,"no last break"']
        self.src.write_bytes(header + b"".join(rows))
        split(self.src, self.out, "csv", max(map(len, rows)), "separate")
        self.assertEqual((self.out / "header.csv").read_bytes(), header)
        self.check_files(header, rows)

    def test_jsonl_preserves_exact_numbers_and_original_manifest(self):
        rows = [b'{"id":9007199254740993}\n', '{"id":"中文","v":"a\\\\b"}'.encode()]
        self.src.write_bytes(b"".join(rows))
        split(self.src, self.out, "jsonl", max(map(len, rows)))
        files = self.check_files(b"", rows)
        with self.assertRaises(FileExistsError):
            split(self.src, self.out, "jsonl", 64)
        self.assertEqual(files, self.check_files(b"", rows))

    def test_incomplete_or_oversized_record_leaves_no_ready_parts(self):
        for fmt, record in [("csv", b'1,x\n2,"open\n'), ("csv", b'1,x\n2,"12345\n6789"\n'),
                            ("csv", b"1,\xff\n"), ("jsonl", b"[]\n"), ("jsonl", b'{}\n{\n')]:
            with self.subTest(fmt=fmt):
                self.src.write_bytes(record)
                with self.assertRaises((ValueError, csv.Error)):
                    split(self.src, self.out, fmt, 10, "none" if fmt == "csv" else None)
                self.assertFalse(self.out.exists())
