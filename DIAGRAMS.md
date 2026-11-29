# Diagramas del Sistema TCG

## 1. Diagrama de dominio (clases y relaciones)

```mermaid
classDiagram
    class UserModel {
        +int id
        +string email
        +string password_hash
        +float balance
        +string role
        +int token_version
        +datetime password_changed_at
        +int failed_login_attempts
        +datetime locked_until
    }
    class CardModel {
        +int id
        +string name
        +string expansion
        +string rarity
        +string card_number
    }
    class CardCondition {
        <<enumeration>>
        MINT
        NEAR_MINT
        PLAYED
        DAMAGED
    }
    class UserCardInventoryModel {
        +int id
        +int user_id
        +int card_id
        +CardCondition condition
        +bool is_for_trade
    }
    class TradeOfferModel {
        +int id
        +int sender_id
        +int receiver_id
        +string status
        +string created_at
    }
    class TradeOfferItemModel {
        +int id
        +int trade_offer_id
        +int inventory_item_id
        +bool is_offered_by_sender
    }
    class RefreshTokenModel {
        +int id
        +int user_id
        +string token_hash
        +string family_id
        +datetime expires_at
        +datetime used_at
        +datetime revoked_at
        +datetime created_at
    }
    class ConsumedResetTokenModel {
        +int id
        +string jti
        +int user_id
        +datetime expires_at
        +datetime used_at
    }

    UserModel "1" --> "*" UserCardInventoryModel : posee
    CardModel "1" --> "*" UserCardInventoryModel : pertenece a
    UserCardInventoryModel --> CardCondition : condicion
    UserModel "1" --> "*" TradeOfferModel : envia
    UserModel "1" --> "*" TradeOfferModel : recibe
    TradeOfferModel "1" --> "*" TradeOfferItemModel : contiene
    UserCardInventoryModel "1" --> "*" TradeOfferItemModel : involucra
    UserModel "1" --> "*" RefreshTokenModel : sesiones
    UserModel "1" --> "*" ConsumedResetTokenModel : tokens de recuperacion usados
```

## 2. Diagrama de datos (modelo entidad-relación)

```mermaid
erDiagram
    users {
        int id PK
        string email UK
        string password_hash
        float balance
        string role
        int token_version
        datetime password_changed_at
        int failed_login_attempts
        datetime locked_until
    }
    cards {
        int id PK
        string name
        string expansion
        string rarity
        string card_number
    }
    user_card_inventory {
        int id PK
        int user_id FK
        int card_id FK
        string condition "MINT, NEAR_MINT, PLAYED o DAMAGED"
        bool is_for_trade
    }
    trade_offers {
        int id PK
        int sender_id FK
        int receiver_id FK
        string status
        string created_at
    }
    trade_offer_items {
        int id PK
        int trade_offer_id FK
        int inventory_item_id FK
        bool is_offered_by_sender
    }
    refresh_tokens {
        int id PK
        int user_id FK
        string token_hash UK
        string family_id
        datetime expires_at
        datetime used_at
        datetime revoked_at
        datetime created_at
    }
    consumed_reset_tokens {
        int id PK
        string jti UK
        int user_id FK
        datetime expires_at
        datetime used_at
    }

    users ||--o{ user_card_inventory : "tiene"
    cards ||--o{ user_card_inventory : "cataloga"
    users ||--o{ trade_offers : "envia"
    users ||--o{ trade_offers : "recibe"
    trade_offers ||--o{ trade_offer_items : "detalla"
    user_card_inventory ||--o{ trade_offer_items : "participa en"
    users ||--o{ refresh_tokens : "abre sesiones"
    users ||--o{ consumed_reset_tokens : "consume"
```

## 3. Diagrama de secuencia: login y renovación de sesión

```mermaid
sequenceDiagram
    actor U as Usuario
    participant API as API (session_router)
    participant DB as Base de datos

    U->>API: POST /auth/login (email, clave)
    API->>DB: Buscar usuario y verificar hash Argon2id
    DB-->>API: Usuario
    API->>DB: Guardar hash del refresh token (nueva familia)
    API-->>U: 200 access token + cookie refresh (HttpOnly) + X-CSRF-Token

    Note over U,API: El access token dura 15 minutos
    U->>API: POST /auth/refresh (cookie + header X-CSRF-Token)
    API->>API: Verificar CSRF (cookie igual al header)
    API->>DB: Buscar refresh token por hash
    alt Token válido y sin usar
        API->>DB: Marcar usado y guardar token nuevo (misma familia)
        API-->>U: 200 access token nuevo + cookie nueva
    else Token ya usado o revocado (posible robo)
        API->>DB: Revocar toda la familia
        API-->>U: 401 REFRESH_TOKEN_REUSED
    end

    U->>API: POST /auth/logout (cookie + X-CSRF-Token)
    API->>DB: Revocar la familia del token
    API-->>U: 204 sin contenido
```