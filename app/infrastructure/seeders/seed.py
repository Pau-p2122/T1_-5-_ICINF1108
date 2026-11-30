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
    (
        "admin@taller.com",
        os.getenv("SEED_ADMIN_PASSWORD", "Admin-Clave-Larga-123"),
        "admin",
        0.0,
    ),
    ("paula@taller.com", "Paula-Clave-Larga-123", "collector", 100.0),
    ("alex@taller.com", "Alex-Clave-Larga-123", "collector", 100.0),
]


def seed_database():
    db = SessionLocal()
    try:
        if db.query(CardModel).count() > 0:
            print("El catálogo ya tiene cartas registradas.")
            return

        db.add_all(
            [
                CardModel(
                    name="Mega Gengar ex",
                    expansion="Ascended Heroes",
                    rarity="Special Illustration Rare",
                    card_number="284",
                ),
                CardModel(
                    name="Pikachu VMAX",
                    expansion="Pitch Black",
                    rarity="Ultra Rare",
                    card_number="050",
                ),
                CardModel(
                    name="Charizard ex",
                    expansion="Ascended Heroes",
                    rarity="Secret Rare",
                    card_number="223",
                ),
                CardModel(
                    name="Mewtwo V",
                    expansion="Base Set",
                    rarity="Holofrare",
                    card_number="075",
                ),
            ]
        )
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
        paula = (
            db.query(UserModel).filter(UserModel.email == "paula@taller.com").first()
        )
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

        db.add_all(
            [
                UserCardInventoryModel(user_id=paula.id, card_id=1, is_for_trade=True),
                # Disponible para trueque: la usa el segundo intercambio de ejemplo
                UserCardInventoryModel(user_id=paula.id, card_id=2, is_for_trade=True),
                UserCardInventoryModel(user_id=alex.id, card_id=3, is_for_trade=True),
                UserCardInventoryModel(user_id=alex.id, card_id=4, is_for_trade=True),
            ]
        )
        db.commit()
        print("¡Inventarios sembrados correctamente!")
    finally:
        db.close()


def _create_trade(db, sender, receiver, sender_card_id, receiver_card_id):
    """Crea un intercambio PENDING, salvo que ya exista uno igual entre ellos."""
    already = (
        db.query(TradeOfferModel)
        .filter_by(sender_id=sender.id, receiver_id=receiver.id, status="PENDING")
        .first()
    )
    if already:
        return False

    item_sender = (
        db.query(UserCardInventoryModel)
        .filter_by(user_id=sender.id, card_id=sender_card_id)
        .first()
    )
    item_receiver = (
        db.query(UserCardInventoryModel)
        .filter_by(user_id=receiver.id, card_id=receiver_card_id)
        .first()
    )
    if not item_sender or not item_receiver:
        print("Faltan los inventarios: corre primero seed_user_inventory().")
        return False

    trade = TradeOfferModel(
        sender_id=sender.id,
        receiver_id=receiver.id,
        status="PENDING",
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(trade)
    db.flush()
    db.add_all(
        [
            TradeOfferItemModel(
                trade_offer_id=trade.id,
                inventory_item_id=item_sender.id,
                is_offered_by_sender=True,
            ),
            TradeOfferItemModel(
                trade_offer_id=trade.id,
                inventory_item_id=item_receiver.id,
                is_offered_by_sender=False,
            ),
        ]
    )
    db.commit()
    return True


def seed_trades():
    db = SessionLocal()
    try:
        paula = (
            db.query(UserModel).filter(UserModel.email == "paula@taller.com").first()
        )
        alex = db.query(UserModel).filter(UserModel.email == "alex@taller.com").first()
        if not paula or not alex:
            print("Faltan los usuarios: corre primero seed_users().")
            return

        # Intercambio 1: Paula ofrece Mega Gengar ex (1) por Charizard ex (3) de Alex
        if _create_trade(db, paula, alex, sender_card_id=1, receiver_card_id=3):
            print("¡Intercambio 1 sembrado! (Paula -> Alex)")
        else:
            print("El intercambio 1 ya existe.")

        # Intercambio 2: Alex ofrece Mewtwo V (4) por Pikachu VMAX (2) de Paula
        if _create_trade(db, alex, paula, sender_card_id=4, receiver_card_id=2):
            print("¡Intercambio 2 sembrado! (Alex -> Paula)")
        else:
            print("El intercambio 2 ya existe.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    seed_users()
    seed_user_inventory()
    seed_trades()
