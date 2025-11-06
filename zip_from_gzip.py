import struct
from types import MethodType
import zipfile


class ZipFileFromGzip(zipfile.ZipFile):
    class GzipStripper:
        def compress(self, data):
            # We need to parse the Gzip header to skip it, as it has optional fields
            header_len = 10
            id1, id2, cm, flg, mtime, xfl, os = struct.unpack("<BBBBIBB", data[:10])
            if id1 != 0x1f or id2 != 0x8b:
                raise ValueError("Bad IDs")
            if flg & (1 << 2):  # FEXTRA
                xlen = struct.unpack("<H", data[header_len:header_len + 2])
                header_len += xlen + 2
            if flg & (1 << 3):  # FNAME
                while data[header_len] != 0:
                    header_len += 1
            if flg & (1 << 4):  # FCOMMENT
                while data[header_len] != 0:
                    header_len += 1
            if flg & (1 << 1):  # FHCRC
                header_len += 2

            # We save the CRC32 and the uncompressed size from the footer, as we'll need them when
            # writing the data to the zip file
            footer_len = 8
            self.crc32, self.isize = struct.unpack("<II", data[-footer_len:])

            # Return the compressed data, stripped of its GZip header and footer
            return data[header_len:-footer_len]

        def flush(self, *args, **kwargs):
            return bytes()

    def _write(self, data):
        # Call _ZipWriteFile.write
        self.oldwrite(data)
        # Patch the values for the CRC and file_size, which would otherwise be those of the
        # compressed data, instead of the uncompressed data
        self._crc = self._compressor.crc32
        self._file_size = self._compressor.isize
        return self._file_size

    def _open_to_write(self, zinfo, force_zip64=False):
        zip = super()._open_to_write(zinfo, force_zip64)
        # We replace the DEFLATE compressor with a fake compressor that simply extracts the
        # DEFLATE'd data from GZip
        zip._compressor = ZipFileFromGzip.GzipStripper()
        zip.oldwrite = zip.write
        zip.write = MethodType(ZipFileFromGzip._write, zip)
        return zip

    def __init__(self, file):
        # This is the only mode we support
        super().__init__(file, "x", zipfile.ZIP_DEFLATED)
