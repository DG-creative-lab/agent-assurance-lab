import * as z from "zod/mini";
import CostLab from "./CostLab";
import AdaptiveLab from "./AdaptiveLab";
import FailureLab from "./FailureLab";
import FalsificationLab from "./FalsificationLab";
import GeneralisationLab from "./GeneralisationLab";
import FormationLab from "./FormationLab";
import LessonLab from "./LessonLab";
import AuthorityLab from "./AuthorityLab";
import DiscoveryLab from "./DiscoveryLab";
import CalibrationLab from "./CalibrationLab";
import TransferLab from "./TransferLab";
import SubstitutionLab from "./SubstitutionLab";
import React, { useEffect, useState } from "react";
import SourceLab from "./SourceLab";
import ValidationLab from "./ValidationLab";
import MerchantLab from "./MerchantLab";
import ReaderLab from "./ReaderLab";
import SkillLab from "./SkillLab";
import CycleLab from "./CycleLab";
import CompletenessLab from "./CompletenessLab";
import RepeatLab from "./RepeatLab";
import ChallengeLab from "./ChallengeLab";
import MemoryLab from "./MemoryLab";
import RetrievalLab from "./RetrievalLab";

import type { Catalogue } from "./app/contracts";
import {
  register,
  RecordingBoundary,
  reader,
  skills,
  unavailable,
  type Viewer,
  type LabApi,
  type Controls,
} from "./features/lab/viewer";
type Props = Pick<Controls, "api" | "save" | "setStudy"> & {
  item: Catalogue["studies"][number];
  Simulation: React.ComponentType<{ study: string; api: LabApi }>;
};
const recordings = new Map<string, Viewer>([
  ["reader", register(reader, ReaderLab)],
  ["skills", register(skills, SkillLab)],
  [
    "sources",
    register(
      z.object({
        study: z.unknown(),
        claims: z.unknown(),
        holdout: z.unknown(),
        hybrid: z.unknown(),
      }),
      SourceLab,
    ),
  ],
  ["lessons", register(z.object({ study: z.unknown() }), LessonLab)],
  ["formation", register(z.object({ study: z.unknown() }), FormationLab)],
  [
    "generalisation",
    register(z.object({ study: z.unknown() }), GeneralisationLab),
  ],
  [
    "falsification",
    register(z.object({ study: z.unknown() }), FalsificationLab),
  ],
  ["failures", register(z.object({ study: z.unknown() }), FailureLab)],
  ["cost", register(z.object({ study: z.unknown() }), CostLab)],
  ["adaptive", register(z.object({ study: z.unknown() }), AdaptiveLab)],
  ["authority", register(z.object({ study: z.unknown() }), AuthorityLab)],
  ["discovery", register(z.object({ study: z.unknown() }), DiscoveryLab)],
  ["calibration", register(z.object({ study: z.unknown() }), CalibrationLab)],
  ["transfer", register(z.object({ study: z.unknown() }), TransferLab)],
  [
    "substitutions",
    register(z.object({ study: z.unknown() }), SubstitutionLab),
  ],
  [
    "memory",
    register(
      z.object({
        gemma: z.unknown(),
        openai: z.unknown(),
        transfer: z.unknown(),
      }),
      MemoryLab,
    ),
  ],
  [
    "retrieval",
    register(z.object({ run: z.unknown(), probe: z.unknown() }), RetrievalLab),
  ],
  ["validation", register(z.object({ run: z.unknown() }), ValidationLab)],
  [
    "merchant",
    register(z.object({ cases: z.unknown(), runs: z.unknown() }), MerchantLab),
  ],
  [
    "challenges",
    register(
      z.object({ panel: z.unknown(), recorded: z.unknown() }),
      ChallengeLab,
    ),
  ],
  [
    "repeats",
    register(z.object({ rows: z.unknown(), saved: z.unknown() }), RepeatLab),
  ],
  [
    "completeness",
    register(
      z.object({ panel: z.unknown(), saved: z.unknown(), study: z.unknown() }),
      CompletenessLab,
    ),
  ],
]);
export default function Study({
  item,
  api,
  save,
  setStudy,
  Simulation,
}: Props) {
  const [loaded, load] = useState<{ id: string; data: unknown } | null>(null),
    [error, fail] = useState(""),
    [started, start] = useState(false);
  const View = recordings.get(item.id);
  useEffect(() => {
    load(null);
    fail("");
    start(false);
    if (!View) return;
    let active = true;
    api("lab-recording", { study: item.id })
      .then((value) => {
        if (active) load({ id: item.id, data: value });
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
    };
  }, [api, item.id, View]);
  return (
    <div className="lab">
      <button className="evBack" onClick={() => setStudy("evaluations")}>
        ← Evaluations
      </button>
      <div className="evMeta">
        {item.subject} · {item.origin} · {item.mode}
      </div>
      {error && <p role="alert">{error}</p>}
      {View ? (
        loaded?.id !== item.id && !error ? (
          <p role="status">Loading recording…</p>
        ) : (
          loaded?.id === item.id && (
            <RecordingBoundary key={item.id}>
              <View
                data={loaded.data}
                {...{ api, save, setStudy }}
                canRun={item.operations.length > 0}
              />
            </RecordingBoundary>
          )
        )
      ) : item.id === "cycle" ? (
        <CycleLab setStudy={setStudy} />
      ) : !["paired", "single"].includes(item.id) ? (
        unavailable
      ) : started ? (
        <Simulation study={item.id} api={api} />
      ) : (
        <>
          <h1>{item.question}</h1>
          <p>
            Run a fictional shopping study locally. Changing its settings will
            recalculate the results. No project files or external requests are
            used.
          </p>
          <button className="evPrimary" onClick={() => start(true)}>
            Run simulation
          </button>
        </>
      )}
    </div>
  );
}
