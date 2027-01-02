from factory_shadow import STAGES, report
REPOS = ["sample/repo" + str(i) for i in range(5)]


def sample(i, n):
    r = REPOS[i]
    h = str(n) * 40
    return dict(pr=dict(number=n, base=dict(repo=dict(full_name=r)), head=dict(sha=h)),
                runs=[dict(id=n, repository=dict(full_name=r), head_sha=h)],
                observations=[dict(repo=r, head=h, pr=n, source="fixture", stage=s,
                                   attempt="a", ready=0, start=8, end=11, cause="clock",
                                   level=2, reproduced=True, counterexample=False,
                                   cohort="low/v1/week", followed=True,
                                   attributable_incident=n == 2) for s in STAGES])


def test():
    data = [sample(i, n) for i in range(5) for n in (1, 2)]
    out = report(data)
    assert len(out["changes"]) == 10 and len(out["candidates"]) == 5
    assert all(x["incidents"] == 1 and x["followed"] == 2 for x in out["outcomes"])
    for item in out["changes"].values():
        assert all(s["wait"] == 8 and s["active"] == 3 for s in item["stages"].values())
    a, b = data[:2]
    rows = a["observations"]
    rows.append(dict(rows[4], attempt="b", counterexample=True))
    rows[0]["start"] = False
    rows[7]["followed"] = None
    result = report([a, b])
    assert not result["candidates"] and result["outcomes"][0]["unknown"] == 1
    assert next(iter(result["changes"].values()))["stages"]["Ledger"]["wait"] is None
    rows[-1].update(reproduced=False, counterexample=False)
    assert not report([a,b])["candidates"]
    empty = sample(0, 3)
    empty["observations"] = []
    assert report([empty])["unobserved"] == 1
    duplicate = sample(0, 3)
    duplicate["pr"]["number"] = 4
    try:
        report([empty, duplicate])
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate revision")
    a["runs"][0]["conclusion"] = None
    for target, field in [(a["runs"][0], "conclusion"), (rows[0], "head"), (rows[0], "repo"), (rows[0], "pr"),
                          (a["runs"][0], "head_sha"), (rows[-1], "attempt")]:
        old = target[field]
        target[field] = "a"
        try:
            report([a])
        except ValueError:
            pass
        else:
            raise AssertionError(field)
        target[field] = old


if __name__ == "__main__":
    test()
