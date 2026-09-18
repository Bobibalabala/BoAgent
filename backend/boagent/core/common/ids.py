"""生成全站 ID。"""

import uuid


def new_id(
    prefix: str | None = None,
    *,
    hyphenated: bool = True,
    length: int | None = None,
) -> str:
    """Build an ID from UUID4 entropy.

    :param prefix: Optional resource prefix; ``None`` means no prefix.
    :param hyphenated: Used only when ``length`` is omitted; include UUID dashes.
    :param length: Total length including prefix and ``.``. Compact hex when set.
    :return: Generated identifier.
    """
    head = _prefix_head(prefix)
    if length is None:
        body = str(uuid.uuid4()) if hyphenated else uuid.uuid4().hex
        return f'{head}{body}'
    random_len = length - len(head)
    if random_len < 1:
        raise ValueError('length is too small for the prefix')
    return f'{head}{_hex_entropy(random_len)}'


def _prefix_head(prefix: str | None) -> str:
    if prefix is None:
        return ''
    if not prefix or '.' in prefix:
        raise ValueError('prefix must be non-empty and must not contain "."')
    return f'{prefix}.'


def _hex_entropy(n: int) -> str:
    chunks: list[str] = []
    while sum(len(part) for part in chunks) < n:
        chunks.append(uuid.uuid4().hex)
    return ''.join(chunks)[:n]
