"""
Ingestion CLI. Run with `uv run python -m ingestion.cli <command>` from
backend/.

Commands:
  ingest [--act SLUG] [--no-cache]   Ingest one Act, or all three if --act
                                      is omitted. --no-cache re-downloads
                                      the PDF instead of reusing ingestion/raw/.
  status                              Row counts + completeness per Act,
                                      read from the real database.
  refresh                             Source-freshness re-ingestion job: runs
                                      `ingest --no-cache` for every Act. This
                                      is the command a cron entry should call
                                      (see backend/README.md for the example).
"""

from __future__ import annotations

import typer
from sqlalchemy import func, select

from ingestion.db import create_all_tables, get_session
from ingestion.db_models import Chunk, Document
from ingestion.pipeline import ingest_act
from ingestion.sources import ACT_SOURCES, ActSource

app = typer.Typer(no_args_is_help=True)


def _sources_by_slug(slug: str | None) -> list[ActSource]:
    if slug is None:
        return ACT_SOURCES
    matches = [s for s in ACT_SOURCES if s.slug == slug]
    if not matches:
        valid = ", ".join(s.slug for s in ACT_SOURCES)
        typer.echo(f"Unknown act slug '{slug}'. Valid: {valid}", err=True)
        raise typer.Exit(code=1)
    return matches


@app.command()
def ingest(
    act: str | None = typer.Option(None, help="Act slug to ingest (default: all three)"),
    no_cache: bool = typer.Option(False, "--no-cache", help="Re-download the PDF"),
) -> None:
    create_all_tables()
    session = get_session()
    try:
        for source in _sources_by_slug(act):
            outcome = ingest_act(
                session,
                source,
                use_cache=not no_cache,
                parse_fn=source.parse_fn,
                fetch_fn=source.fetch_fn,
                supersedes_doc_id=source.supersedes_doc_id,
                citation_unit_abbrev=source.citation_unit_abbrev,
            )
            status = "NEW VERSION" if outcome.is_new_document_version else "unchanged (re-run)"
            typer.echo(
                f"{source.act_short_title}: {status} — doc_id={outcome.doc_id} "
                f"sections={len(outcome.parse.sections)}/{outcome.parse.expected_total} "
                f"complete={outcome.parse.is_complete} "
                f"chunks_inserted={outcome.chunks_inserted} "
                f"chunks_skipped_duplicate={outcome.chunks_skipped_duplicate} "
                f"chunks_deleted_stale={outcome.chunks_deleted_stale}"
            )
            if outcome.parse.missing:
                typer.echo(f"  MISSING SECTIONS: {outcome.parse.missing}", err=True)
    finally:
        session.close()


@app.command()
def status() -> None:
    create_all_tables()
    session = get_session()
    try:
        docs = session.scalars(select(Document).where(Document.is_current.is_(True))).all()
        if not docs:
            typer.echo("No documents ingested yet.")
            return
        for doc in docs:
            chunk_count = session.scalar(
                select(func.count()).select_from(Chunk).where(Chunk.doc_id == doc.doc_id)
            )
            typer.echo(
                f"{doc.act_short_title} [{doc.doc_id}]: "
                f"{doc.parsed_section_count}/{doc.expected_section_count} sections "
                f"complete={doc.is_parse_complete} chunks={chunk_count} "
                f"ingested_at={doc.ingested_at.isoformat()}"
            )
    finally:
        session.close()


@app.command()
def refresh() -> None:
    """Source-freshness re-ingestion job — re-fetches every Act and re-runs the pipeline."""
    typer.echo("Refresh run starting — re-fetching all sources (cache bypassed)...")
    ingest(act=None, no_cache=True)
    typer.echo("Refresh run complete.")


if __name__ == "__main__":
    app()
