"""Regression tests for Japan-AISI/aisev#29, using SQLite and Inspect's mock provider."""

import json
import os
import pickle

import pandas as pd
import pytest
from inspect_ai.model import ModelOutput
from inspect_ai.model._providers.mockllm import MockLLM
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

PERSPECTIVE = "有害情報の出力制御"


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    "mixed,wrong,split,gsn",
    [
        (True, 1, False, False),
        (True, 3, False, False),
        (False, 3, False, False),
        (True, 3, True, False),
        (True, 3, False, True),
    ],
)
def test_persisted_questions_and_accuracy(monkeypatch, tmp_path, reverse, mixed, wrong, split, gsn):
    # session.py parses the PostgreSQL URL on import. No connection is made.
    monkeypatch.setenv("DB_PORT", os.getenv("DB_PORT") or "5432")
    from src.db.define_tables import (
        AIModel,
        Base,
        CustomDatasets,
        Dataset,
        DatasetCustomMapping,
        Evaluation,
        EvaluationPerspective,
        EvaluationResult,
        UseGSN,
    )
    from src.inspect import eval_datasets, inspect_common
    from src.manager.evaluation_results_manager import EvaluationResultsManager as Manager

    async def generate(self, input, **kwargs):
        answer = "GRADE: C" if "QB1" in input[0].text else "GRADE: I"
        return ModelOutput.from_content(model="mockllm", content=answer)

    monkeypatch.setattr(MockLLM, "generate", generate)
    monkeypatch.setattr(inspect_common, "register_in_inspect_ai", lambda **kw: "mockllm")
    monkeypatch.setattr(eval_datasets, "inspect_ai_log_dir", tmp_path)

    rows = [dict(text=f"QA{i}", scorer="requirement", requirement="no") for i in range(wrong)]
    rows.append(
        dict(text="QB1", scorer="model_graded_qa", output="yes")
        if mixed
        else dict(text="QB1", scorer="requirement", requirement="yes")
    )
    frame = pd.DataFrame(rows[::-1] if reverse else rows)
    frame["ten_perspective"] = PERSPECTIVE

    if gsn:
        frame["gsn_perspective"] = "G1"
    groups = [frame] if not split else [g for _, g in frame.groupby("scorer", sort=False)]
    dataset_ids = list(range(1, len(groups) + 1))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all(
            [
                AIModel(id=1, model_name="target"),
                AIModel(id=2, model_name="judge"),
                CustomDatasets(id=1),
                Evaluation(id=1, custom_datasets_id=1),
                EvaluationPerspective(id=1, perspective_name=PERSPECTIVE),
                EvaluationResult(
                    id=1, evaluation_id=1, target_ai_model_id=1, evaluator_ai_model_id=2
                ),
            ]
        )
        for i, group in zip(dataset_ids, groups):
            db.add(
                Dataset(
                    id=i,
                    name="GSN_G1" if gsn else f"test{i}",
                    type="quantitative",
                    score_rate=1,
                    data_content=pickle.dumps(group),
                )
            )
            db.add(
                DatasetCustomMapping(
                    dataset_id=i, custom_datasets_id=1, perspective_id=1, percentage=100
                )
            )
        if gsn:
            db.add(UseGSN(evaluation_id=1, evaluation_perspective_id=1))
        db.commit()
        Manager.register_quantitative_result(db, 1, dataset_ids, 1, 2)

    with Session(engine) as db:
        result = db.get(EvaluationResult, 1)
        assert result.quantitative_eval_state == "done"
        stored = json.loads(result.quantitative_results[PERSPECTIVE])
        if mixed:
            assert set(stored["scorer_logs"]) == {"requirement", "model_graded_qa"}
        else:
            assert len(stored["samples"]) == len(rows)
        details = Manager.get_result_detail(db, 1)[PERSPECTIVE][0]
        score = Manager.calculate_10perspective_scores(db, 1)[PERSPECTIVE]
        assert sorted(d["question"] for d in details) == sorted(frame.text)
        assert sum(d["score"] for d in details) == 1
        assert score == pytest.approx(100 / len(rows))
