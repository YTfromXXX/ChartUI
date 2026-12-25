"""Merge the subgraph SDL files into one executable schema.

apollo_book_rack.graphql is canonical: shared enums and types (BookCategory, ChannelDoorState, SignatureVerification, FikuNodeCoord, ...) live there only.
A subgraph may add types and Query fields but may not redefine a type of the base, and must keep its own names prefixed (types "Letter...", Query fields "letter...").
Any clash is an error, never a silent overwrite.
"""
from graphql import parse, print_ast
from graphql.language import ast


class MergeError(ValueError):
    pass


def _query(doc):
    qs = [d for d in doc.definitions if isinstance(d, ast.ObjectTypeDefinitionNode) and d.name.value == "Query"]
    return qs[0] if qs else None


def merge_sdl(base_sdl, extra_sdl, prefix):
    """Returns the merged SDL text. `prefix` is the subgraph's type prefix, e.g. "Letter" (its Query fields use the lower-case form)."""
    base, extra = parse(base_sdl), parse(extra_sdl)
    taken = {d.name.value for d in base.definitions if hasattr(d, "name") and d.name}
    fields_taken = {f.name.value for f in _query(base).fields}
    low = prefix[0].lower() + prefix[1:]
    out_defs = []
    for d in extra.definitions:
        if not hasattr(d, "name") or d.name is None:
            raise MergeError("unsupported definition in the subgraph")
        name = d.name.value
        if isinstance(d, ast.ObjectTypeDefinitionNode) and name == "Query":
            continue
        if name in taken:
            raise MergeError("type %s is already defined by the base schema; the base definition is canonical, do not redefine it" % name)
        if not name.startswith(prefix):
            raise MergeError("type %s must start with %s" % (name, prefix))
        taken.add(name)
        out_defs.append(d)
    q = _query(extra)
    new_fields = []
    for f in (q.fields if q else []):
        n = f.name.value
        if n in fields_taken:
            raise MergeError("Query.%s already exists" % n)
        if not n.startswith(low):
            raise MergeError("Query.%s must start with %s" % (n, low))
        fields_taken.add(n)
        new_fields.append(f)
    qb = _query(base)
    merged_q = ast.ObjectTypeDefinitionNode(description=qb.description, name=qb.name, interfaces=qb.interfaces, directives=qb.directives, fields=tuple(qb.fields) + tuple(new_fields))
    defs = [merged_q if d is qb else d for d in base.definitions] + out_defs
    return print_ast(ast.DocumentNode(definitions=tuple(defs)))
