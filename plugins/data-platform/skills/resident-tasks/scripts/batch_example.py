"""Example only. Run with --self-test for synthetic data without the platform."""
import json
import sys


def transform_batch(records):
    """Filter tombstones and explicitly skipped events. Emit one value per item."""
    groups = []
    for record in records:
        if record.value is None:
            groups.append([])
            continue
        event = json.loads(record.value.decode("utf-8"))
        if not isinstance(event, dict) or type(event.get("skip", False)) is not bool:
            raise ValueError("invalid event")
        if event.get("skip", False):
            groups.append([])
            continue
        items = event.get("items")
        if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            raise ValueError("invalid items")
        groups.append([item.encode("utf-8") for item in items])
    return groups


def self_test():
    from types import SimpleNamespace

    values = [None, b'{"skip":true}', b'{"items":["one"]}', b'{"items":["two","three"]}']
    groups = transform_batch([SimpleNamespace(value=value) for value in values])
    if groups != [[], [], [b"one"], [b"two", b"three"]]:
        raise ValueError("unexpected result")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        from platform_stream import serve

        serve(transform_batch)
