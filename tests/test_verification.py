from seekai.verification import Claim, verify

CTX = [
    "[Agreement | SCHEDULE C]\n2. 20% of the BALANCE AMOUNT - at the time of foundation.\n"
    "3. 15% of the BALANCE AMOUNT - upon casting of first slab.\n4. 15% of the BALANCE AMOUNT - upon casting of second slab.\n"
    "5. 15% of the BALANCE AMOUNT - upon casting of third slab\n6. 15% of the BALANCE AMOUNT - upon casting of fourth slab",
    "A promoter shall not accept a sum more than ten per cent of the cost of the apartment as an advance payment",
]


def run(text, block, quote, calc="", question=""):
    return verify([Claim(text, block, quote, calc)], CTX, question)[0]


def test_supported_claim_passes():
    c = run("20% of the balance is due at foundation.", 0, "20% of the BALANCE AMOUNT - at the time of foundation")
    assert c.verified, c.reason


def test_invented_quote_is_dropped():
    c = run("25% is due at foundation.", 0, "25% of the BALANCE AMOUNT - at the time of foundation")
    assert not c.verified


def test_wrong_number_with_real_quote_is_dropped():
    c = run("30% is due at foundation.", 0, "20% of the BALANCE AMOUNT - at the time of foundation")
    assert not c.verified and "30" in c.reason


def test_number_elsewhere_in_same_block_does_not_support_claim():
    source = "Employees may carry over five days of leave. Full-time employees receive twenty days annually."
    claim = Claim("Employees may carry over twenty days of leave.", 0,
                  "Employees may carry over five days of leave.")
    result = verify([claim], [source])[0]
    assert not result.verified and "20" in result.reason


def test_negating_an_affirmative_quote_is_rejected():
    source = "Employees may carry over five days of leave."
    claim = Claim("Employees may not carry over leave.", 0, source)
    assert not verify([claim], [source])[0].verified


def test_calculation_cannot_repeat_one_source_value_without_evidence():
    source = "There is one instalment of 15%."
    claim = Claim("The total is 60%.", 0, source, calc="15+15+15+15=60")
    assert not verify([claim], [source])[0].verified


def test_shown_arithmetic_is_accepted():
    c = run("The four slab instalments add up to 60%.", 0, "15% of the BALANCE AMOUNT - upon casting of first slab",
            calc="15+15+15+15=60")
    assert c.verified, c.reason


def test_arithmetic_on_numbers_not_in_source_is_rejected():
    c = run("They add up to 80%.", 0, "15% of the BALANCE AMOUNT - upon casting of first slab", calc="20+20+20+20=80")
    assert not c.verified


def test_wrong_block_citation_is_repaired():
    c = run("The advance limit is ten per cent.", 0, "shall not accept a sum more than ten per cent of the cost")
    assert c.verified and c.chunk == 1


def test_premise_correction_may_restate_the_question_figure():
    q = "Why can promoters take 25% as an advance?"
    ok = run("Not 25%: the limit is ten per cent.", 1, "shall not accept a sum more than ten per cent of the cost", question=q)
    bad = run("Yes, promoters can take 25%.", 1, "shall not accept a sum more than ten per cent of the cost", question=q)
    assert ok.verified and not bad.verified


def test_typo_in_compound_number_word_is_read():
    from seekai.matching import numbers_in
    assert 45.0 in numbers_in("refund the excess money within forth-five days")
    assert 45.0 not in numbers_in("the fourth floor and five rooms")  # no hyphenated compound


OCR = ("the Authority shall appoint in consultation with the appropriate Government one or more judicial officer "
       "as deemed necessary, who is or has been a District Judge to be an a dj u e a tin g o f fice r for holding")


def test_clean_quote_over_garbled_ocr_tail_verifies_on_the_matched_span():
    quote = ("the Authority shall appoint in consultation with the appropriate Government one or more judicial officer "
             "as deemed necessary, who is or has been a District Judge to be an adjudicating officer for holding")
    c = verify([Claim("The adjudicating officer must be or have been a District Judge.", 0, quote)], [OCR])[0]
    assert c.verified and c.partial, c.reason


def test_claim_resting_on_the_unmatched_tail_is_rejected():
    quote = ("the Authority shall appoint in consultation with the appropriate Government one or more judicial officer "
             "as deemed necessary, who is or has been a District Judge to be an adjudicating officer for holding "
             "hearings every Tuesday at the Patna headquarters building")
    c = verify([Claim("Hearings are held every Tuesday at the Patna headquarters building.", 0, quote)], [OCR])[0]
    assert not c.verified


def test_number_word_glued_by_ocr_is_read():
    from seekai.matching import numbers_in
    assert 60.0 in numbers_in("file an appeal within a period ofsixty days")
    assert 30.0 in numbers_in("withinthirty days")
    assert 10.0 not in numbers_in("the often quoted listen")  # 'often', 'listen' are words, not glue


def test_elided_quote_verifies_each_fragment():
    src = ("The Chairperson and Members shall hold office for a term not exceeding five years from the date on "
           "which he enters upon his office, but shall not be eligible for re-appointment")
    ok = verify([Claim("The Chairperson cannot be re-appointed.", 0,
                       "shall hold office for a term not exceeding five years ... shall not be eligible for re-appointment")],
                [src])[0]
    bad = verify([Claim("The Chairperson can serve ten years.", 0,
                        "shall hold office for a term not exceeding ten years ... shall be eligible for re-appointment")],
                 [src])[0]
    assert ok.verified, ok.reason
    assert not bad.verified


ACT71 = ("(1) For the purpose of adjudging compensation under sections 12, 14, 18 and\nsection 19, the Authority shall "
         "appoint in consultation with the appropriate Government one or more judicial officer. (2) The application "
         "for adjudging compensation shall be dealt with by the adjudicating officer as expeditiously as possible.")


def test_unusable_quote_is_reanchored_to_the_source_sentence():
    stitched = "For the purpose of adjudging compensation under sub-section (1), shall be dealt ... the adjudicating officer"
    c = verify([Claim("Compensation is adjudged under sections 12, 14, 18 and 19.", 0, stitched)], [ACT71])[0]
    assert c.verified and (c.partial or c.anchored), c.reason


def test_reanchoring_never_accepts_numbers_the_sentence_lacks():
    stitched = "For the purpose of adjudging compensation under sub-section (1), shall be dealt ... the adjudicating officer"
    c = verify([Claim("Compensation is adjudged under sections 12, 14, 17 and 19.", 0, stitched)], [ACT71])[0]
    assert not c.verified


def test_paraphrased_quote_is_reanchored():
    c = verify([Claim("Compensation is adjudged under sections 12, 14, 18 and 19.", 0,
                      "compensation is decided under the listed sections by the officer")], [ACT71])[0]
    assert c.verified and c.anchored, c.reason


def test_reanchoring_needs_most_of_the_claims_words():
    c = verify([Claim("Appeals go to the Supreme Court within ninety days.", 0, "appeals go to the court")], [ACT71])[0]
    assert not c.verified


def test_reanchoring_looks_in_other_retrieved_blocks():
    nxt = "(2) The application for adjudging compensation shall be dealt with by the adjudicating officer."
    c = verify([Claim("Compensation is adjudged under sections 12, 14, 18 and 19.", 1,
                      "adjudging compensation ... dealt with by the adjudicating officer under the listed sections")],
               [ACT71, nxt])[0]
    assert c.verified and c.anchored and c.chunk == 0, c.reason
