from datetime import datetime
from typing import TYPE_CHECKING, TypedDict
import logging

from yomu.core.sql import Sql
from yomu.core.models import Category, Chapter, Manga, Source

logger = logging.getLogger(__name__)

if TYPE_CHECKING:

    class RateLimitDict(TypedDict):
        rate: int
        per: int
        unit: str

    class CategoryDict(TypedDict):
        id: int
        name: str

    class SourceDict(TypedDict):
        id: int
        name: str
        base_url: str
        rate_limit: RateLimitDict
        has_filters: bool
        filters: dict
        supports_latest: bool
        supports_search: bool

    class MangaDict(TypedDict):
        id: int
        source: int | None
        title: str
        description: str | None
        author: str | None
        artist: str | None
        thumbnail: str
        library: bool
        initialized: bool
        url: str

    class ChapterDict(TypedDict):
        id: int
        number: int
        manga: int
        title: str
        uploaded: int
        downloaded: bool
        read: bool
        url: str


def convert_source_to_json(source: Source) -> SourceDict:
    rate_limit = (
        {
            "rate": source.rate_limit.rate,
            "per": source.rate_limit.per,
            "unit": source.rate_limit.unit,
        }
        if source.rate_limit is not None
        else None
    )

    filters = [
        {"key": key, **source_filter} for key, source_filter in source.filters.items()
    ]

    return {
        "id": source.id,
        "name": source.name,
        "base_url": source.BASE_URL,
        "rate_limit": rate_limit,
        "has_filters": source.has_filters,
        "filters": filters,
        "supports_latest": source.supports_latest,
        "supports_search": source.supports_search,
    }


def convert_category_to_json(category: Category) -> CategoryDict:
    return {"id": category.id, "name": category.name}


def convert_manga_to_json(manga: Manga) -> MangaDict:
    return {
        "id": manga.id,
        "source": manga.source.id,
        "title": manga.title,
        "description": manga.description,
        "author": manga.author,
        "artist": manga.artist,
        "thumbnail": manga.thumbnail,
        "library": manga.library,
        "initialized": manga.initialized,
        "url": manga.url,
    }


def convert_chapter_to_json(chapter: Chapter) -> ChapterDict:
    return {
        "id": chapter.id,
        "number": chapter.number,
        "manga": chapter.manga.id,
        "title": chapter.title,
        "uploaded": (
            chapter.uploaded.timestamp() if chapter.uploaded is not None else -1
        ),
        "downloaded": chapter.downloaded,
        "read": chapter.read,
        "url": chapter.url,
    }


def get_manga_by_id(sql: Sql, id: int) -> Manga | None:
    query = sql.create_query()
    query.prepare("SELECT * FROM mangas WHERE id = :id")
    query.bindValue(":id", id)
    if query.exec() and query.first():
        source = sql.app.source_manager.get_source(query.value("source"))
        return Manga(
            id=query.value("id"),
            source=source,
            title=query.value("title"),
            description=query.value("description"),
            author=query.value("author"),
            artist=query.value("artist"),
            thumbnail=query.value("thumbnail"),
            url=query.value("url"),
            library=query.value("library"),
            initialized=bool(query.value("initialized")),
        )

    return None


def get_chapter_by_id(sql: Sql, chapter_id: int) -> Chapter | None:
    query = sql.create_query()
    query.prepare(
        "SELECT * FROM chapters INNER JOIN mangas ON mangas.id = chapters.manga_id WHERE chapters.id = :chapter_id;"
    )
    query.bindValue(":chapter_id", chapter_id)

    if not query.exec():
        return logger.error(
            f"Failed to get chapter with id {chapter_id} - {query.lastError().text()}"
        )

    if not query.first():
        return None

    source = sql.app.source_manager.get_source(query.value("mangas.source"))
    if source is None:
        return None

    manga = Manga(
        id=query.value("mangas.id"),
        source=source,
        title=query.value("mangas.title"),
        description=query.value("mangas.description"),
        author=query.value("mangas.author"),
        artist=query.value("mangas.artist"),
        thumbnail=query.value("mangas.thumbnail"),
        url=query.value("mangas.url"),
        library=bool(query.value("mangas.library")),
        initialized=bool(query.value("mangas.initialized")),
    )

    uploaded = query.value("chapters.uploaded")
    uploaded = datetime.fromtimestamp(uploaded) if uploaded != -1 else None

    return Chapter(
        id=query.value("chapters.id"),
        number=query.value("chapters.number"),
        manga=manga,
        title=query.value("chapters.title"),
        uploaded=uploaded,
        url=query.value("chapters.url"),
        downloaded=bool(query.value("chapters.downloaded")),
        read=bool(query.value("chapters.read")),
    )
