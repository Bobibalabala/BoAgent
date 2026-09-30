"""Create a local BoAgent user or administrator account."""

import argparse
import asyncio
from collections.abc import Sequence
from getpass import getpass
import sys

from boagent.core.http.exceptions import ConflictError
from boagent.core.infra.database import DatabaseManager
from boagent.core.infra.database import UnitOfWork
from boagent.modules.users.application.service import UserService


def parse_args(args: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line options."""
    parser = argparse.ArgumentParser(description='Create a BoAgent user account.')
    parser.add_argument('--username', help='Account username; prompted when omitted.')
    parser.add_argument('--email', help='Optional account email.')
    parser.add_argument('--nickname', help='Optional display nickname.')
    parser.add_argument(
        '--admin',
        action='store_true',
        help='Create an administrator account instead of a regular user.',
    )
    return parser.parse_args(args)


def _read_password() -> str:
    """Read and confirm a password without echoing it."""
    password = getpass('Password: ')
    confirmation = getpass('Confirm password: ')
    if password != confirmation:
        raise ValueError('Passwords do not match.')
    if not password:
        raise ValueError('Password cannot be empty.')
    if len(password.encode('utf-8')) > 72:
        raise ValueError('Password must be at most 72 UTF-8 bytes.')
    return password


async def create_user(
    username: str,
    password: str,
    email: str | None,
    nickname: str | None,
    is_admin: bool,
) -> str:
    """Create an account and return its normalized username."""
    async with UnitOfWork() as uow:
        service = UserService(uow.session)
        user = await service.aregister(
            username,
            password,
            email,
            nickname,
        )
        if is_admin:
            user.role = 'admin'
        return user.username


async def _run(args: argparse.Namespace) -> int:
    """Create an account using the configured database."""
    username = args.username or input('Username: ')
    if not username.strip():
        print('Username cannot be empty.', file=sys.stderr)
        return 1

    try:
        password = _read_password()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    db = DatabaseManager.get_instance()
    await db.astartup()
    try:
        created_username = await create_user(
            username,
            password,
            args.email,
            args.nickname,
            args.admin,
        )
    except ConflictError:
        print('An account with this username or email already exists.', file=sys.stderr)
        return 1
    finally:
        await db.ashutdown()

    role = 'admin' if args.admin else 'user'
    print(f'Created {role} account: {created_username}')
    return 0


def main(args: Sequence[str] | None = None) -> int:
    """Run the account creation command."""
    options = parse_args(args)
    try:
        return asyncio.run(_run(options))
    except (KeyboardInterrupt, EOFError):
        print('Account creation cancelled.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
