import os
import shutil

PAYLOAD_DIRS = ("python", "nuke", "resources", "bin", "tests")

PAYLOAD_FILES = ("CHANGELOG.md", "README.md", "LICENSE")


def main():
    src = os.environ["REZ_BUILD_SOURCE_PATH"]
    installing = os.environ.get("REZ_BUILD_INSTALL") == "1"
    dst = os.environ["REZ_BUILD_INSTALL_PATH"] if installing else os.environ["REZ_BUILD_PATH"]

    for sub in PAYLOAD_DIRS:
        s = os.path.join(src, sub)
        if os.path.isdir(s):
            d = os.path.join(dst, sub)
            if os.path.exists(d):
                shutil.rmtree(d)
            shutil.copytree(s, d)
            print("copied {} -> {}".format(sub, d))

    for name in PAYLOAD_FILES:
        s = os.path.join(src, name)
        if os.path.isfile(s):
            d = os.path.join(dst, name)
            shutil.copyfile(s, d)
            print("copied {} -> {}".format(name, d))


if __name__ == "__main__":
    main()
