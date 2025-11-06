#!/usr/bin/env -S uvx --python 3.12 pytest

from zip_from_gzip import ZipFileFromGzip
import gzip
import io
import os
import pytest
from zipfile import ZipFile, ZIP_DEFLATED


def input_files():
    return [
        [("test.txt", b"This is a successful test")],
        [("test_binary_1", os.urandom(2_000_000)),
         ("test_binary_2", os.urandom(2_000_000))],
        [("large_binary", os.urandom(12_000_000))]
    ]


@pytest.mark.parametrize("files", input_files())
def test_zip(files):
    # We create in-memory GZip files
    gzipped_files = []
    for name, data in files:
        compressed_data = io.BytesIO()
        compressor = gzip.GzipFile(fileobj=compressed_data, mode="wb", compresslevel=9)
        compressor.write(data)
        compressor.close()
        compressed_data.seek(0)
        gzipped_files.append((name, compressed_data.read()))

    # ... we add them to an in-memory Zip archive
    zipped_data = io.BytesIO()
    archive = ZipFileFromGzip(zipped_data)
    for name, gzip_data in gzipped_files:
        archive.writestr(name, gzip_data)
    archive.close()
    zipped_data.seek(0)

    # ... and we decompress the files in the archive and test their content
    archive = ZipFile(zipped_data, 'r', ZIP_DEFLATED)
    for name, data in files:
        decompressed_data = archive.read(name)
        assert decompressed_data == data
