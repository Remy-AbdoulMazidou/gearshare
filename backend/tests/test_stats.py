from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.models import Item, Reservation, User
from app.repositories.stats import StatsRepository
from app.services.stats import StatsService


def _ajouter_reservation(
    db: Session,
    item: Item,
    borrower: User,
    statut: str,
    *,
    debut: date,
    duree: int = 1,
) -> Reservation:
    reservation = Reservation(
        item_id=item.id,
        borrower_id=borrower.id,
        date_debut=debut,
        date_fin=debut + timedelta(days=duree),
        statut=statut,
    )
    db.add(reservation)
    db.flush()
    return reservation


def _service(db: Session) -> StatsService:
    return StatsService(StatsRepository(db))


def test_stats_ac_01_1_objet_sans_reservation_a_zero(
    db: Session, alice: User, objets_alice: list[Item]
) -> None:
    resultat = _service(db).get_for_owner(alice.id)

    assert len(resultat.objets) == len(objets_alice)
    objet = resultat.objets[0]
    assert objet.item_id == objets_alice[1].id
    assert objet.demandes == 0
    assert objet.en_attente == 0
    assert objet.acceptees == 0
    assert objet.refusees == 0
    assert objet.annulees == 0
    assert objet.jours == 0
    assert objet.revenu == Decimal("0.00")
    assert objet.taux_acceptation is None


def test_stats_ac_01_2_repartition_des_statuts(
    db: Session,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    objet = objets_alice[0]
    statuts = ("en_attente", "active", "terminee", "refusee", "annulee")
    for index, statut in enumerate(statuts):
        _ajouter_reservation(
            db,
            objet,
            bob if index % 2 == 0 else third_user,
            statut,
            debut=date(2026, 1, 1) + timedelta(days=index * 10),
            duree=2,
        )

    ligne = next(
        row
        for row in _service(db).get_for_owner(alice.id).objets
        if row.item_id == objet.id
    )

    assert ligne.demandes == 5
    assert ligne.en_attente == 1
    assert ligne.acceptees == 2
    assert ligne.refusees == 1
    assert ligne.annulees == 1


def test_stats_ac_01_3_taux_et_arrondi_des_moitiees_vers_le_haut(
    db: Session,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    objet = objets_alice[0]
    _ajouter_reservation(
        db, objet, bob, "active", debut=date(2026, 1, 1)
    )
    for index in range(7):
        _ajouter_reservation(
            db,
            objet,
            third_user,
            "refusee",
            debut=date(2026, 2, 1) + timedelta(days=index * 10),
        )

    ligne = next(
        row
        for row in _service(db).get_for_owner(alice.id).objets
        if row.item_id == objet.id
    )

    assert ligne.acceptees == 1
    assert ligne.refusees == 7
    assert ligne.taux_acceptation == 13


def test_stats_ac_01_4_taux_absent_sans_decision(
    db: Session,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    objet = objets_alice[0]
    _ajouter_reservation(
        db, objet, bob, "en_attente", debut=date(2026, 1, 1)
    )
    _ajouter_reservation(
        db, objet, third_user, "annulee", debut=date(2026, 2, 1)
    )

    ligne = next(
        row
        for row in _service(db).get_for_owner(alice.id).objets
        if row.item_id == objet.id
    )

    assert ligne.taux_acceptation is None


def test_stats_ac_01_5_jours_et_revenu(
    db: Session,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    objet = objets_alice[1]
    reservations = (
        ("active", date(2027, 1, 1), 2),
        ("active", date(2027, 2, 1), 5),
        ("terminee", date(2026, 1, 1), 3),
        ("en_attente", date(2027, 3, 1), 8),
        ("refusee", date(2026, 3, 1), 11),
        ("annulee", date(2026, 4, 1), 13),
    )
    for index, (statut, debut, duree) in enumerate(reservations):
        _ajouter_reservation(
            db,
            objet,
            bob if index % 2 == 0 else third_user,
            statut,
            debut=debut,
            duree=duree,
        )

    ligne = next(
        row
        for row in _service(db).get_for_owner(alice.id).objets
        if row.item_id == objet.id
    )

    assert ligne.jours == 10
    assert ligne.revenu == Decimal("105.00")


def test_stats_ac_01_6_total(
    db: Session,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    premier, deuxieme = objets_alice[:2]
    _ajouter_reservation(
        db, premier, bob, "active", debut=date(2026, 1, 1), duree=2
    )
    _ajouter_reservation(
        db, premier, third_user, "refusee", debut=date(2026, 2, 1)
    )
    for index in range(8):
        _ajouter_reservation(
            db,
            deuxieme,
            bob if index % 2 == 0 else third_user,
            "refusee",
            debut=date(2026, 3, 1) + timedelta(days=index * 10),
        )

    total = _service(db).get_for_owner(alice.id).total

    assert total.demandes == 10
    assert total.en_attente == 0
    assert total.acceptees == 1
    assert total.refusees == 9
    assert total.annulees == 0
    assert total.jours == 2
    assert total.revenu == Decimal("17.00")
    assert total.taux_acceptation == 10


def test_stats_ac_01_1_tri_et_departage(
    db: Session,
    alice: User,
    bob: User,
    objets_alice: list[Item],
) -> None:
    nombre_demandes = (2, 2, 2, 3)
    for objet, nombre in zip(objets_alice, nombre_demandes, strict=True):
        for index in range(nombre):
            _ajouter_reservation(
                db,
                objet,
                bob,
                "en_attente",
                debut=date(2026, 1, 1) + timedelta(days=index * 10),
            )

    lignes = _service(db).get_for_owner(alice.id).objets

    assert [ligne.item_id for ligne in lignes] == [
        objets_alice[3].id,
        objets_alice[1].id,
        objets_alice[2].id,
        objets_alice[0].id,
    ]


def test_stats_ac_01_1_une_seule_requete_sql(
    db: Session,
    alice: User,
    bob: User,
    objets_alice: list[Item],
) -> None:
    for index, objet in enumerate(objets_alice):
        _ajouter_reservation(
            db,
            objet,
            bob,
            "en_attente",
            debut=date(2026, 1, 1) + timedelta(days=index * 10),
        )

    requetes: list[str] = []

    def compter_requete(conn, cursor, statement, parameters, context, executemany):
        requetes.append(statement)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", compter_requete)
    try:
        _service(db).get_for_owner(alice.id)
    finally:
        event.remove(connection, "before_cursor_execute", compter_requete)

    assert len(requetes) == 1
