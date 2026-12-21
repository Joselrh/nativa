import argparse
import getpass
import sys

from .db import Base, engine, SessionLocal
from .models import User
from .security import hash_password
from .migrations import migrate_schema


def ensure_schema():
    Base.metadata.create_all(engine)
    migrate_schema(engine)


def create_admin(email: str, name: str):
    email = email.strip().lower()
    name = name.strip()
    if not email or '@' not in email:
        raise ValueError('Debes indicar un correo válido.')
    if len(name) < 2:
        raise ValueError('El nombre debe tener al menos 2 caracteres.')

    password = getpass.getpass('Contraseña del administrador: ')
    confirm = getpass.getpass('Confirmar contraseña: ')
    if password != confirm:
        raise ValueError('Las contraseñas no coinciden.')
    if len(password) < 8:
        raise ValueError('La contraseña debe tener al menos 8 caracteres.')

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            raise ValueError('Ya existe una cuenta con ese correo. Usa el comando promote para convertirla en administrador.')
        user = User(name=name, email=email, password_hash=hash_password(password), role='admin', is_active=True)
        db.add(user)
        db.commit()
        print(f'Administrador creado: {email}')
    finally:
        db.close()


def promote_admin(email: str):
    email = email.strip().lower()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise ValueError('No existe una cuenta con ese correo.')
        user.role = 'admin'
        user.is_active = True
        db.commit()
        print(f'Cuenta promovida a administrador: {email}')
        print('La contraseña existente se conserva.')
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description='Administración de cuentas con rol admin para Nativa.')
    sub = parser.add_subparsers(dest='command', required=True)

    p_create = sub.add_parser('create', help='Crear una cuenta administrativa nueva.')
    p_create.add_argument('--email', required=True)
    p_create.add_argument('--name', required=True)

    p_promote = sub.add_parser('promote', help='Promover una cuenta existente a administrador.')
    p_promote.add_argument('--email', required=True)

    args = parser.parse_args()
    ensure_schema()
    try:
        if args.command == 'create':
            create_admin(args.email, args.name)
        else:
            promote_admin(args.email)
    except ValueError as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
