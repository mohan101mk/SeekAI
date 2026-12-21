from seekai.matching import contains, norm, numbers_in, term_present


def test_norm_unifies_quotes_and_dashes():
    assert norm("“Act’’ — 2016") == norm('"Act\'\' - 2016')


def test_numbers_in_reads_digits_words_and_amounts():
    assert 45.0 in numbers_in("within forty-five days")
    assert 10000.0 in numbers_in("ten thousand rupees")
    assert 10000.0 in numbers_in("₹10,000")
    assert 67.0 in numbers_in("age of sixty-seven years")
    assert 100000.0 in numbers_in("1 lakh")


def test_contains_tolerates_ocr_glue_and_slips():
    page = "prevrous written consent of at least two-thirds ofthe allottees, other than the promoter"
    assert contains(page, "previous written consent of at least two-thirds of the allottees")


def test_contains_never_fuzzes_numbers_or_ordinals():
    assert not contains("15% of the BALANCE AMOUNT - upon casting of third slab",
                        "15% of the BALANCE AMOUNT - upon casting of first slab")
    assert not contains("within 20 days after obtaining the occupancy certificate",
                        "within 30 days after obtaining the occupancy certificate")


def test_contains_rejects_numeric_and_word_fragments():
    assert not contains("The employee receives 150 days per calendar year.",
                        "The employee receives 50 days per calendar year.")
    assert not contains("The employee is unpaid.", "paid")
    assert not contains("The balance is 10.5 dollars.", "The balance is 10")
    assert not contains("The balance is -10 dollars per person.", "10 dollars per person")
    assert numbers_in("The balance is -10 dollars.") == [-10.0]


def test_contains_rejects_text_without_word_boundaries():
    assert not contains("Providedthatdifferentdatesmaybeappointedfordifferentprovisions",
                        "Provided that different dates may be appointed")


def test_contains_does_not_match_scattered_common_words():
    filler = "the cat sat on the mat and the dog of the house ran " * 50
    assert not contains(filler, "the promoter shall refund the money of the allottee")


def test_term_alternatives():
    assert term_present("They need two thirds of allottees", "two-thirds|2/3")
    assert not term_present("a simple majority", "two-thirds|2/3")


def test_ocr_confused_number_word_is_read():
    assert 30.0 in numbers_in("within thiity days after obtaining the occupancy certificate")


def test_ordinary_words_are_not_read_as_ocr_numbers():
    assert numbers_in("the fifth floor, often within fifty days") == [50.0]
    assert numbers_in("the thirst for a fifth share") == []
