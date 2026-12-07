import pkgutil
from importlib import import_module
from typing import Optional


# TODO: move to common package
def import_submodules(package, recursive=True):
    """
    Import all submodules of a module, recursively, including subpackages
    """
    results = {}
    package = import_module(package) if isinstance(package, str) else package
    for loader, name, is_pkg in pkgutil.walk_packages(package.__path__):
        full_name = package.__name__ + "." + name
        results[full_name] = import_module(full_name)
        if recursive and is_pkg:
            results.update(import_submodules(full_name))
    return results


def get_qualified_table(table: str, schema: Optional[str] = None):
    objs = []
    if schema:
        objs.append(schema)
    objs.append(table)
    return ".".join(objs)
