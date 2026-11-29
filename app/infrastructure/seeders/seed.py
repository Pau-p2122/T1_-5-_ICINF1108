import os
from datetime import datetime, timezone

from app.infrastructure.database import SessionLocal
from app.infrastructure.models.orm_models import (
    CardModel,
    TradeOfferItemModel,
    TradeOfferModel,
    UserCardInventoryModel,
    UserModel,
)
from app.security.passwords import hash_password

# Solo para desarrollo. El admin se puede cambiar con SEED_ADMIN_PASSWORD en el .env
SEED_USERS = [
    ("admin@taller.com", os.getenv("SEED_ADMIN_PASSWORD", "Admin-Clave-Larga-123"), "admin", 0.0),
    ("paula@taller.com", "Paula-Clave-Larga-123", "collector", 100.0),
    ("alex@taller.com", "Alex-Clave-Larga-123", "collector", 100.0),
]


def seed_database():
    db = SessionLocal()
    try:
        if db.query(CardModel).count() > 0:
            print("El catálogo ya tiene cartas registradas.")
            return

        db.add_all([
            CardModel(name="Mega Gengar ex", expansion="Ascended Heroes", rarity="Special Illustration Rare", card_number="284"),
            CardModel(name="Pikachu VMAX", expansion="Pitch Black", rarity="Ultra Rare", card_number="050"),
            CardModel(name="Charizard ex", expansion="Ascended Heroes", rarity="Secret Rare", card_number="223"),
            CardModel(name="Mewtwo V", expansion="Base Set", rarity="Holofrare", card_number="075"),
        ])
        db.commit()
        print("¡Catálogo de cartas sembrado con éxito!")
    finally:
        db.close()


def seed_users():
    db = SessionLocal()
    try:
        for email, password, role, balance in SEED_USERS:
            user = db.query(UserModel).filter(UserModel.email == email).first()
            if user is None:
                db.add(
                    UserModel(
                        email=email,
                        password_hash=hash_password(password),
                        role=role,
                        balance=balance,
                    )
                )
                print(f"Usuario creado: {email} ({role})")
            elif not user.password_hash.startswith("$argon2"):
                # Usuarios de siembras anteriores con hash de mentira (hash1, hash2)
                user.password_hash = hash_password(password)
                user.role = role
                print(f"Usuario actualizado con contraseña real: {email}")
        db.commit()
    finally:
        db.close()


def seed_user_inventory():
    db = SessionLocal()
    try:
        paula = db.query(UserModel).filter(UserModel.email == "paula@taller.com").first()
        alex = db.query(UserModel).filter(UserModel.email == "alex@taller.com").first()
        if not paula or not alex:
            print("Faltan los usuarios: corre primero seed_users().")
            return

        has_inventory = (
            db.query(UserCardInventoryModel)
            .filter(UserCardInventoryModel.user_id == alex.id)
            .first()
        )
        if has_inventory:
            print("Los usuarios de ejemplo ya tienen inventario registrado.")
            return

        db.add_all([
            UserCardInventoryModel(user_id=paula.id, card_id=1, is_for_trade=True),
            UserCardInventoryModel(user_id=paula.id, card_id=2, is_for_trade=False),
            UserCardInventoryModel(user_id=alex.id, card_id=3, is_for_trade=True),
            UserCardInventoryModel(user_id=alex.id, card_id=4, is_for_trade=True),
        ])
        db.commit()
        print("¡Inventarios sembrados correctamente!")
    finally:
        db.close()


def seed_trades():
    db = SessionLocal()
    try:
        if db.query(TradeOfferModel).count() > 0:
            print("Ya hay intercambios registrados.")
            return

        paula = db.query(UserModel).filter(UserModel.email == "paula@taller.com").first()
        alex = db.query(UserModel).filter(UserModel.email == "alex@taller.com").first()
        if not paula or not alex:
            print("Faltan los usuarios: corre primero seed_users().")
            return

        item_sender = db.query(UserCardInventoryModel).filter_by(user_id=paula.id, card_id=1).first()
        item_receiver = db.query(UserCardInventoryModel).filter_by(user_id=alex.id, card_id=3).first()
        if not item_sender or not item_receiver:
            print("Faltan los inventarios: corre primero seed_user_inventory().")
            return

        trade = TradeOfferModel(
            sender_id=paula.id,
            receiver_id=alex.id,
            status="PENDING",
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        db.add(trade)
        db.flush()

        db.add_all([
            TradeOfferItemModel(trade_offer_id=trade.id, inventory_item_id=item_sender.id, is_offered_by_sender=True),
            TradeOfferItemModel(trade_offer_id=trade.id, inventory_item_id=item_receiver.id, is_offered_by_sender=False),
        ])
        db.commit()
        print("¡Intercambio de ejemplo sembrado!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    seed_users()
    seed_user_inventory()
    seed_trades()