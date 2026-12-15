from seekai.router import route_question


def test_routes():
    assert route_question("Within how many days must the promoter refund?").kind == "numeric"
    assert route_question("What percentage is due at the time of foundation in the payment plan?").kind == "table"
    assert route_question("Do the agreement and the Act agree on the defect period?").kind == "multi"
    assert route_question("Who chairs the Central Advisory Council?").kind == "narrative"
