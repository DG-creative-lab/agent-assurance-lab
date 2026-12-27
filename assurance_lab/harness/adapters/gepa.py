"""Optional GEPA bridge. Only the injected reflection callable can propose policy text."""


def optimise(evaluate, train, validation, seed, reflect):
    try:
        from gepa.optimize_anything import (
            EngineConfig,
            GEPAConfig,
            ReflectionConfig,
            optimize_anything,
        )
    except ImportError as exc:
        raise ValueError("Install the optional memory extra to run GEPA.") from exc
    result = optimize_anything(
        seed_candidate=seed,
        evaluator=evaluate,
        dataset=train,
        valset=validation,
        config=GEPAConfig(
            engine=EngineConfig(
                seed=17,
                parallel=False,
                max_metric_calls=32,
                max_candidate_proposals=2,
                candidate_selection_strategy="pareto",
                track_best_outputs=False,
            ),
            reflection=ReflectionConfig(
                reflection_lm=reflect,
                reflection_minibatch_size=len(train),
                reflection_prompt_template="Reader instruction: <curr_param>\nTraining feedback: <side_info>\nImprove the reader instruction.",
            ),
        ),
    )
    return {
        "policy": result.best_candidate,
        "validation": result.val_aggregate_scores,
        "winner": result.best_idx,
        "metric_calls": result.total_metric_calls,
    }
