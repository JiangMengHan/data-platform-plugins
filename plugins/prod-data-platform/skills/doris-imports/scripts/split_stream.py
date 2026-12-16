"""Prepare complete-record Stream Load files locally. No network or platform client."""
import argparse
import csv
import hashlib
import json
import os
import stat
import sys
import uuid
from contextlib import ExitStack
from pathlib import Path


def invalid_constant(_):
    raise ValueError("nonstandard JSON constant")


def records(source, fmt, limit, delimiter):
    # csv.reader consumes as many physical lines as the current record needs.
    # Keep their original bytes instead of re-encoding parsed cells.
    buf = bytearray()

    def physical_lines():
        while True:
            line = source.readline(limit - len(buf) + 1)
            if not line:
                return
            if len(buf) + len(line) > limit:
                raise ValueError("single record exceeds max-bytes")
            buf.extend(line)
            yield line.decode("utf-8")

    if fmt == "csv":
        previous = csv.field_size_limit(limit)
        try:
            for _ in csv.reader(physical_lines(), delimiter=delimiter, strict=True):
                yield buf
                buf.clear()
        finally:
            csv.field_size_limit(previous)
    else:
        for line in physical_lines():
            item = json.loads(line, parse_int=str, parse_float=str, parse_constant=invalid_constant)
            if not isinstance(item, dict):
                raise ValueError("expected one JSON object per line")
            yield buf
            buf.clear()


def split(path, destination, fmt, limit, header=None, delimiter=","):
    if not 1 <= limit <= 128 << 20 or fmt not in ("csv", "jsonl"):
        raise ValueError("invalid format or limit")
    if fmt == "csv":
        if header not in ("none", "separate") or len(delimiter) != 1 or delimiter in '"\r\n\0':
            raise ValueError("CSV requires explicit header policy and one valid delimiter")
    elif header is not None or delimiter != ",":
        raise ValueError("CSV options with JSONL")
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("regular input file required")
    with path.open("rb") as src, ExitStack() as cleanup:
        start = os.fstat(src.fileno())
        if not stat.S_ISREG(start.st_mode):
            raise ValueError("regular input file required")
        destination.mkdir(mode=0o700)
        cleanup.callback(destination.rmdir)

        def create(name):
            target = destination / name
            stream = target.open("xb")
            cleanup.callback(target.unlink)
            cleanup.callback(stream.close)
            return stream

        manifest = {"format": fmt, "header": header, "files": []}
        if fmt == "csv":
            manifest["delimiter"] = delimiter
        source_hash = hashlib.sha256()
        part = None
        for number, record in enumerate(records(src, fmt, limit, delimiter), 1):
            source_hash.update(record)
            if number == 1 and header == "separate":
                with create("header.csv") as header_file:
                    header_file.write(record)
                manifest["headerSha256"] = hashlib.sha256(record).hexdigest()
                continue
            if part is None or part.tell() + len(record) > limit:
                if part is not None:
                    part.close()
                name = f"part-{len(manifest['files']) + 1:06d}.{fmt}"
                part = create(name)
                digest = hashlib.sha256()
                info = {"name": name, "records": 0, "idempotencyKey": uuid.uuid4().hex}
                manifest["files"].append(info)
            part.write(record)
            digest.update(record)
            info.update(records=info["records"] + 1, expectedBytes=part.tell(), expectedSha256=digest.hexdigest())
        if part is None:
            raise ValueError("no data records")
        part.close()
        end = os.fstat(src.fileno())
        if start.st_size != end.st_size or start.st_mtime_ns != end.st_mtime_ns or src.tell() != end.st_size:
            raise ValueError("source changed")
        manifest.update(sourceBytes=end.st_size, sourceSha256=source_hash.hexdigest())
        with create("manifest.json") as result:
            result.write(json.dumps(manifest, indent=2).encode("ascii") + b"\n")
        cleanup.pop_all()
        return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="new private directory")
    parser.add_argument("--format", choices=("csv", "jsonl"), required=True)
    parser.add_argument("--max-bytes", type=int, required=True)
    parser.add_argument("--header", choices=("none", "separate"), help="required for CSV")
    parser.add_argument("--delimiter", default=",", help="one CSV separator character")
    args = parser.parse_args()
    try:
        result = split(args.source, args.output, args.format, args.max_bytes, args.header, args.delimiter)
    except (OSError, ValueError, csv.Error, RecursionError):
        print("切分失败，请核对输入文件、全新输出目录、UTF-8 格式、表头设置及单条记录大小。", file=sys.stderr)
        return 1
    print(f"已按完整记录生成 {len(result['files'])} 份本地数据和 manifest.json，未提交导入。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
