import json
from contextlib import ExitStack

from tests.support import Rig, draft_sample


def run(rig):
    session = "tone-reference"
    revision = rig.publish(draft_sample("two_channels"))
    rig.opened(session, revision)
    channels = ("B1", "B2")
    paths = {
        channel: rig.ok("B", "/listen-path", session=session, channel=channel)["path"]
        for channel in channels
    }

    rig.stop("A")
    responses = [
        rig.call("B", "/listen", session=session, operation="r-" + channel, channel=channel, db=71)
        for channel in channels
    ]
    if [item.status for item in responses] != [200, 200]:
        raise AssertionError([(item.status, item.data) for item in responses])
    records = [item.data for item in responses]
    rig.start("A")

    finishes = [rig.finish(name, session)["finish"] for name in ("A", "B")]
    sealed = rig.ok("console", "/seal", session=session, finishes=finishes, records=records)
    if sealed["status"] != "sealed":
        raise AssertionError(sealed)
    volume = rig.ok("console", "/volume", volume_id=sealed["volume_id"])
    archived = {desk["desk"]: desk["records"] for desk in volume["desks"]}
    if archived != {"A": [], "B": records}:
        raise AssertionError(archived)

    observed = {
        "paths": paths,
        "sequences": [record["data"]["sequence"] for record in records],
        "over_limit": [record["data"]["over_limit"] for record in records],
        "volume_channels": [record["data"]["channel"] for record in archived["B"]],
    }
    expected = {
        "paths": {"B1": ["B1", "A1", "S"], "B2": ["B2", "S"]},
        "sequences": [1, 2],
        "over_limit": [True, True],
        "volume_channels": ["B1", "B2"],
    }
    if observed != expected:
        raise AssertionError({"expected": expected, "observed": observed})
    return observed


def main():
    with ExitStack() as resources:
        observed = run(Rig(resources.callback))
    print(json.dumps(observed, sort_keys=True))


if __name__ == "__main__":
    main()
