"""生成全站 ID。"""

import uuid


def new_id(
    prefix: str | None = None,
    *,
    hyphenated: bool = False,
    length: int | None = 16,
) -> str:
    """Build an ID from UUID4 entropy.

    :param prefix: Optional resource prefix; ``None`` means no prefix.
    :param hyphenated: Include UUID dashes when length is None.
    :param length: Random part length (excludes prefix and ``.``). Default 16. None means full UUID.
    :return: Generated identifier.
    """
    head = _prefix_head(prefix)
    if length is None:
        # 完整 UUID，根据 hyphenated 决定是否带中横杠
        body = str(uuid.uuid4()) if hyphenated else uuid.uuid4().hex
        return f'{head}{body}'
    if length < 1:
        raise ValueError('length must be at least 1')
    body = _hex_entropy(length)
    return f'{head}{body}'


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
