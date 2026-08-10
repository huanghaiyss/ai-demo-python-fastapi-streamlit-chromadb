from app.services.documents import normalize_text, split_text


def test_normalize_text():
    assert normalize_text("A  B\r\n\r\n\r\nC") == "A B\n\nC"


def test_split_text_keeps_all_regions():
    text = "第一段。" * 80 + "\n\n" + "第二段。" * 80
    chunks = split_text(text, chunk_size=120, overlap=20)
    assert len(chunks) > 2
    assert "第一段" in chunks[0]
    assert "第二段" in chunks[-1]
    assert all(len(chunk) <= 120 for chunk in chunks)


def test_short_text_is_one_chunk():
    assert split_text("短文档", chunk_size=100, overlap=10) == ["短文档"]

