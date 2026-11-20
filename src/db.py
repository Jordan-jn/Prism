"""Database connection and initialization utilities."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import pandas as pd
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import DATABASE_URL, ITEMS_CSV
from .models import Base, Item, ItemTag, Tag


# SQLite foreign key enforcement
@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_engine(db_url: str = DATABASE_URL) -> Engine:
    return create_engine(db_url, echo=False)


engine = get_engine()
SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""
    session: Session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Create all tables in the database."""
    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)


def load_items(csv_path: str | Path = ITEMS_CSV, session: Session | None = None) -> int:
    """Idempotently load items and tags from items.csv into the database.
    
    Returns the total number of items loaded.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Items CSV not found at {path}")

    df = pd.read_csv(path)
    
    def _do_load(sess: Session) -> int:
        # Check if already loaded
        existing_count = sess.query(Item).count()
        if existing_count > 0:
            return existing_count

        # 1. Populate all unique tags
        tag_cache: dict[str, Tag] = {t.name: t for t in sess.query(Tag).all()}
        all_tags_in_csv = set()
        for tags_str in df["tags"].dropna():
            all_tags_in_csv.update(str(tags_str).split())

        for tag_name in sorted(all_tags_in_csv):
            if tag_name not in tag_cache:
                new_tag = Tag(name=tag_name)
                sess.add(new_tag)
                tag_cache[tag_name] = new_tag
        sess.flush()

        # 2. Populate items and item_tags
        for row in df.itertuples(index=False):
            item = Item(
                id=int(row.item_id),
                domain=str(row.domain),
                title=str(row.title),
                creator=str(row.creator) if pd.notna(row.creator) else "",
                year=int(row.year) if pd.notna(row.year) else None,
                description=str(row.description) if pd.notna(row.description) else "",
                popularity=float(row.popularity) if pd.notna(row.popularity) else 0.0,
                source_id=str(row.source_id) if pd.notna(row.source_id) else "",
            )
            sess.add(item)
            sess.flush()

            if pd.notna(row.tags):
                for tag_name in str(row.tags).split():
                    tag = tag_cache.get(tag_name)
                    if tag:
                        sess.add(ItemTag(item_id=item.id, tag_id=tag.id, weight=1.0, source="dataset"))

        sess.commit()
        return len(df)

    if session is not None:
        return _do_load(session)
    else:
        with get_session() as sess:
            return _do_load(sess)


if __name__ == "__main__":
    init_db()
    count = load_items()
    print(f"Database initialized and loaded with {count} items.")
