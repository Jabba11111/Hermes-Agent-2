import asyncio
from pathlib import Path

from hermes.agent.messages import Message, Role
from hermes.learning import Nudger, Profiler, SkillCreator, Summarizer
from hermes.rl import TrajectoryBatch, compress_trajectory, decompress_trajectory
from hermes.rl.trajectory import Trajectory, TrajectoryStep, generate


def test_nudger_fires_on_cadence():
    transcript = [Message(role=Role.user, content=f"q{i}") for i in range(6)]
    nudges = Nudger(every_n_turns=6).evaluate(transcript)
    assert nudges and nudges[0].reason == "turn_cadence"


def test_summarizer_falls_back_to_heuristic():
    summ = Summarizer(provider_name="fake")
    transcript = [Message(role=Role.user, content="hello world")]
    out = asyncio.run(summ.summarise(transcript))
    assert "hello" in out or out.startswith("[fake]")


def test_skill_creator_writes_file(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    from hermes.config import settings as s

    s.get_settings.cache_clear()
    sc = SkillCreator()
    path = sc.create([Message(role=Role.user, content="Please summarise reports")], summary="do X then Y")
    assert path.exists()
    assert "auto-generated" in path.read_text(encoding="utf-8")


def test_profiler_roundtrip():
    p = Profiler()
    p.record("pref", "uses Windows")
    assert "Windows" in (p.query("pref") or "")


def test_trajectory_generate_and_compress(tmp_path):
    batch = asyncio.run(generate(["hello", "bye"]))
    assert len(batch.trajectories) == 2
    out = tmp_path / "traj.jsonl"
    batch.save(out)
    comp = compress_trajectory(out)
    rows = decompress_trajectory(comp)
    assert len(rows) == 2


def test_trajectory_step_serialises():
    t = Trajectory(prompt="p", steps=[TrajectoryStep(role="user", content="x")])
    TrajectoryBatch([t]).save(Path("/tmp/_hermes_traj_test.jsonl")).unlink()
