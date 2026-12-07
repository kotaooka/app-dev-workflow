import os
import sys
import zipfile


def main():
    if len(sys.argv) < 4:
        print("usage: zip_dir.py <base> <out> <path>...", file=sys.stderr)
        return 2
    base, out, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in paths:
            top = os.path.join(base, rel)
            if os.path.isfile(top):
                files = [top]
            else:
                files = [
                    os.path.join(d, f)
                    for d, _, fs in os.walk(top)
                    for f in fs
                ]
            for path in sorted(files):
                name = os.path.relpath(path, base).replace(os.sep, "/")
                z.write(path, name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
