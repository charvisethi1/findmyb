from findmyb.db.models import Base


def test_expected_tables_exist() -> None:
    expected = {
        "businesses",
        "business_sources",
        "business_locations",
        "business_contacts",
        "categories",
        "business_categories",
        "products",
        "crawl_runs",
        "crawl_urls",
        "source_state",
        "users",
        "business_claims",
        "user_interactions",
    }
    assert expected <= set(Base.metadata.tables)


def test_every_business_field_table_cascades_on_delete() -> None:
    for name in ("business_locations", "business_contacts", "business_categories", "products"):
        fk = next(fk for fk in Base.metadata.tables[name].foreign_keys if fk.column.table.name == "businesses")
        assert fk.ondelete == "CASCADE", name
