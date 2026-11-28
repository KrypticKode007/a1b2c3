import tempfile
from pathlib import Path
from core.workspace_indexer import LocalWorkspaceIndexer

def test_workspace_indexer_csv_and_markdown_citations():
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "q4_revenue.csv"
        csv_path.write_text("Month,Revenue\nOctober,12500\nNovember,18400\n", encoding="utf-8")

        md_path = Path(tmpdir) / "policy.md"
        md_path.write_text("All client contracts require 30-day written notice.", encoding="utf-8")

        memories = []
        triples = []
        indexer = LocalWorkspaceIndexer(
            store_actr_fn=memories.append,
            ingest_triple_fn=lambda s, p, o: triples.append((s, p, o)),
        )
        result = indexer.index_directory(tmpdir)

        assert result["ok"] is True
        assert result["files_indexed"] == 2
        assert result["chunks_stored"] >= 3
        assert any("[q4_revenue.csv | Row 2]" in m and "12500" in m for m in memories)
        assert any("[policy.md | File Content]" in m for m in memories)
        assert len(triples) == 2
