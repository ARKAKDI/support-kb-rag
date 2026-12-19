from kbrag.corpus import split_article
from kbrag.text import stem, tokenize


def test_split_article_into_sections():
    md = "# Refunds\n\n## Issuing a refund\nText one.\n\n## How long refunds take\nText two.\nMore.\n"
    chunks = split_article("refunds", md)
    assert [c.id for c in chunks] == ["refunds#issuing-a-refund", "refunds#how-long-refunds-take"]
    assert chunks[1].body == "Text two. More."
    assert chunks[0].text.startswith("Refunds. Issuing a refund.")


def test_knowledge_base_loads(chunks):
    assert len(chunks) == 59
    assert len({c.id for c in chunks}) == len(chunks)


def test_tokenize_stems_and_keeps_codes():
    assert stem("refunds") == stem("refunded") == "refund"
    toks = tokenize("Why did do_not_honor happen to the payouts?")
    assert "do_not_honor" in toks and "honor" in toks
    assert "payout" in toks and "the" not in toks
