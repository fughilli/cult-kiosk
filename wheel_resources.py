import os

try:
    IN_BAZEL = True
    from rules_python.python import runfiles
    r = runfiles.Create()
except:
    import sysconfig
    IN_BAZEL = False


def Rlocation(path: str) -> str:
    if IN_BAZEL:
        return r.Rlocation(path)

    components = os.path.split(path)
    return os.path.join(sysconfig.get_path('purelib'), *components[1:])
