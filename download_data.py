"""Descarga/verifica la muestra oficial Coderhouse sin modificar los CSV."""
import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FILES = {
    "ag_news_train.csv": ("1TSlFi4d7Nu4K-FW1QFaR3MEe2cahfxxj", 1976352,
                         "923ca3cb5bf0537e1d15b01840c762092cddfae7e1a48af0faa5b10b0812fe71"),
    "ag_news_test.csv": ("18hrrgrXT6469bdOwSRhSqQvtKdcVPpYq", 490425,
                        "f71b40d115917ee508a84377aa35c08986d4b435e633b922214476ee1e9fd2ea"),
}


def verify(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        raise ValueError(f"Archivo ausente o tamaño incorrecto: {path}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != digest:
        raise ValueError(f"SHA-256 incorrecto: {path}")


def ensure_file(directory, name, spec, check_only=False):
    file_id, size, digest = spec
    target = directory / name
    if target.exists() or check_only:
        verify(target, size, digest)
    else:
        urls = (
            f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t",
            f"https://drive.google.com/uc?export=download&id={file_id}",
        )
        errors = []
        for url in urls:
            temp = None
            try:
                request = Request(url, headers={"User-Agent": "DSIII-data-download/1.0"})
                with urlopen(request, timeout=60) as response:
                    content = response.read(size + 1)
                with NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as stream:
                    temp = Path(stream.name)
                    stream.write(content)
                verify(temp, size, digest)
                temp.replace(target)
                break
            except (OSError, ValueError) as exc:
                errors.append(str(exc))
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
        else:
            raise RuntimeError(
                f"No se pudo descargar {name}. Usar el enlace oficial con acceso autorizado: "
                f"https://drive.google.com/file/d/{file_id}/view. "
                f"Guardar el CSV sin modificar en {directory}. Detalles: {'; '.join(errors)}"
            )
    print(f"PASS: {name} | {size} bytes | SHA-256 {digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "ag_news")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    if not args.check_only:
        args.data_dir.mkdir(parents=True, exist_ok=True)
    for name, spec in FILES.items():
        ensure_file(args.data_dir, name, spec, args.check_only)
    print("PASS: insumos oficiales verificados")


if __name__ == "__main__":
    main()
