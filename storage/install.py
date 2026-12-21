"""Install a checksummed MinIO build for the container architecture."""
import hashlib
import pathlib
import sys
import tarfile
import urllib.request
import zipfile

import zstandard

packages = {
    "amd64": ("64", "ha770c72", "4de06c59e37080837f9c6c3b40f1eac87c4b8dbf2f693b453de721bbe3354b72"),
    "arm64": ("aarch64", "h8af1aa0", "84a0516f97e804e69ee536f7fd634a9c1ab3a29ae04e2502c16295bb051b6d2c"),
}
arch, build, digest = packages[sys.argv[1]]
url = f"https://conda.anaconda.org/conda-forge/linux-{arch}/minio-server-2025.10.15.17.29.55-{build}_1.conda"
package = pathlib.Path("server.conda")
urllib.request.urlretrieve(url, package)
if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
    raise RuntimeError("MinIO package checksum mismatch")
with zipfile.ZipFile(package) as archive:
    name = next(n for n in archive.namelist() if n.startswith("pkg-"))
    with zstandard.ZstdDecompressor().stream_reader(archive.open(name)) as stream:
        with tarfile.open(fileobj=stream, mode="r|") as tar:
            for entry in tar:
                if entry.name == "bin/minio" and entry.isfile():
                    binary = pathlib.Path("/usr/local/bin/minio")
                    binary.write_bytes(tar.extractfile(entry).read())
                    binary.chmod(0o755)
                    break
package.unlink()
