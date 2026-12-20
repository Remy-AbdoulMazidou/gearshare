from decimal import ROUND_FLOOR, Decimal, InvalidOperation

from pydantic import BaseModel, ConfigDict, Field, field_validator

# OFFSET est un bigint dans PostgreSQL : au-delà, la base refuse la requête.
SKIP_MAX = 2**63 - 1
RECHERCHE_LONGUEUR_MIN = 3
RECHERCHE_LONGUEUR_MAX = 100
MESSAGE_TARIF_MAX = "Le tarif maximum doit être un nombre strictement positif."
MESSAGE_RECHERCHE_CARACTERE_NUL = "La recherche ne doit pas contenir de caractère nul."
# Plus grand tarif que peut contenir la colonne tarif_jour, Numeric(8, 2).
TARIF_JOUR_MAX = Decimal("999999.99")
CENTIME = Decimal("0.01")


class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: float = Field(gt=0)
    disponible: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: float | None = Field(default=None, gt=0)
    disponible: bool | None = None


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    owner: OwnerRead
    titre: str
    description: str | None
    tarif_jour: float
    disponible: bool


class ItemDetail(ItemRead):
    reputation_moyenne: float | None
    reputation_nombre: int


class ItemsQuery(BaseModel):
    """Paramètres de requête de GET /items. Les paramètres inconnus sont ignorés."""

    skip: int = Field(default=0, ge=0, le=SKIP_MAX)
    limit: int = Field(default=20, ge=1, le=100)
    q: str | None = None
    disponible: bool | None = None
    tarif_max: Decimal | None = None

    @field_validator("q")
    @classmethod
    def valider_q(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        valeur = valeur.strip()
        if not valeur:
            return None
        # PostgreSQL refuse le caractère NUL dans un texte.
        if "\x00" in valeur:
            raise ValueError(MESSAGE_RECHERCHE_CARACTERE_NUL)
        if len(valeur) < RECHERCHE_LONGUEUR_MIN:
            raise ValueError(
                f"La recherche doit contenir au moins {RECHERCHE_LONGUEUR_MIN} caractères."
            )
        if len(valeur) > RECHERCHE_LONGUEUR_MAX:
            raise ValueError(
                f"La recherche doit contenir au plus {RECHERCHE_LONGUEUR_MAX} caractères."
            )
        return valeur

    @field_validator("tarif_max", mode="before")
    @classmethod
    def valider_tarif_max(cls, valeur: object) -> Decimal | None:
        if valeur is None:
            return None
        try:
            tarif = Decimal(str(valeur))
        except InvalidOperation:
            raise ValueError(MESSAGE_TARIF_MAX) from None
        if not tarif.is_finite() or tarif <= 0:
            raise ValueError(MESSAGE_TARIF_MAX)
        # Au-delà, tous les objets passent le filtre ; un très grand nombre ferait
        # en plus déborder le numeric de PostgreSQL.
        tarif = min(tarif, TARIF_JOUR_MAX)
        # tarif_jour est au centime près : arrondir au centime inférieur ne change
        # aucun résultat, et évite qu'un nombre minuscule fasse déborder le numeric.
        return tarif.quantize(CENTIME, rounding=ROUND_FLOOR)
