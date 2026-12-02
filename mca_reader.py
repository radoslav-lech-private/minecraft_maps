import struct
import zlib
import nbtlib
import io


class Region:

    def __init__(self, filename):
        self.file = open(filename, "rb")


    def get_chunk(self, cx, cz):

        index = cx + cz * 32

        self.file.seek(index * 4)

        data = self.file.read(4)

        offset = int.from_bytes(data[:3], "big")
        sectors = data[3]

        if offset == 0:
            return None

        self.file.seek(offset * 4096)

        length = int.from_bytes(
            self.file.read(4),
            "big"
        )

        compression = self.file.read(1)

        compressed = self.file.read(length-1)


        if compression == b'\x02':
            raw = zlib.decompress(compressed)

        else:
            raise Exception(
                "Unknown compression"
            )
        return nbtlib.File.parse(io.BytesIO(raw))