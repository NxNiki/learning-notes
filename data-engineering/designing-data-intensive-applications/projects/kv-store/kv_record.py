"""On-disk record format shared by every store in this project.

This file is complete. The four stores built on top of it are the exercise.

Every record on disk has this layout:

    crc32 (4 bytes) | flags (1 byte) | key length (4) | value length (4) | key | value

- crc32 is a checksum of every byte after it. If a crash cuts a record short,
  or the bytes on disk are damaged, the checksum no longer matches and the
  record is treated as the end of the file instead of being read as garbage.
- flags = 1 marks a tombstone: a record that says "this key was deleted".
  Its value is empty.
- The lengths are unsigned 32-bit big-endian integers. Keys and values are
  text, stored as UTF-8.
"""

import struct
import zlib
from dataclasses import dataclass
from typing import BinaryIO, Iterator

_CRC = struct.Struct(">I")
_BODY_HEADER = struct.Struct(">BII")  # flags, key length, value length
HEADER_SIZE = _CRC.size + _BODY_HEADER.size  # 13 bytes
TOMBSTONE_FLAG = 1


@dataclass(frozen=True)
class Record:
    key: str
    value: str | None  # None means this record is a tombstone

    @property
    def is_tombstone(self) -> bool:
        return self.value is None


def encode(key: str, value: str | None) -> bytes:
    """Encode one record. Pass value=None to write a tombstone."""
    k = key.encode("utf-8")
    v = b"" if value is None else value.encode("utf-8")
    flags = TOMBSTONE_FLAG if value is None else 0
    body = _BODY_HEADER.pack(flags, len(k), len(v)) + k + v
    return _CRC.pack(zlib.crc32(body)) + body


def read_record(f: BinaryIO) -> Record | None:
    """Read the record at the file's current position.

    Returns None at the end of the file, and also when the record is cut
    short or its checksum does not match (a torn or damaged write).
    """
    header = f.read(HEADER_SIZE)
    if len(header) < HEADER_SIZE:
        return None
    (crc,) = _CRC.unpack_from(header)
    flags, key_len, value_len = _BODY_HEADER.unpack_from(header, _CRC.size)
    payload = f.read(key_len + value_len)
    if len(payload) < key_len + value_len:
        return None
    if zlib.crc32(header[_CRC.size:] + payload) != crc:
        return None
    key = payload[:key_len].decode("utf-8")
    value = None if flags & TOMBSTONE_FLAG else payload[key_len:].decode("utf-8")
    return Record(key, value)


def iter_records(f: BinaryIO) -> Iterator[tuple[int, int, Record]]:
    """Yield (start offset, end offset, record) from the current position.

    Stops at the end of the file or at the first torn or damaged record.
    The end offset of the last record yielded is where the valid data ends:
    a store that is reopened after a crash should truncate the file there
    before appending to it again.
    """
    while True:
        start = f.tell()
        record = read_record(f)
        if record is None:
            return
        yield start, f.tell(), record
