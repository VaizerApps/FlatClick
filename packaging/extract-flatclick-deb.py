import io
import sys
import tarfile
from pathlib import Path

package, destination = map(Path, sys.argv[1:3])
destination.mkdir(parents=True, exist_ok=True)

with package.open("rb") as stream:
    if stream.read(8) != b"!<arch>\n":
        raise SystemExit("Érvénytelen Debian csomag.")

    while True:
        header = stream.read(60)

        if len(header) != 60 or header[58:60] != b"\x60\n":
            raise SystemExit("Hibás archívumfejléc.")

        name = header[:16].decode("ascii").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip())
        data = stream.read(size)

        if len(data) != size:
            raise SystemExit("Hiányos csomag.")

        if size % 2:
            stream.read(1)

        if name.startswith("data.tar"):
            with tarfile.open(
                fileobj=io.BytesIO(data), mode="r:*"
            ) as archive:
                if hasattr(tarfile, "data_filter"):
                    archive.extractall(destination, filter="data")
                else:
                    archive.extractall(destination)
            break

print("Kibontva:", package.name)
