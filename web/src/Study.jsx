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

const recordings = {
  sources: SourceLab,
  lessons: LessonLab,
  formation: FormationLab,
  generalisation: GeneralisationLab,
  falsification: FalsificationLab,
  failures: FailureLab,
  cost: CostLab,
  adaptive: AdaptiveLab,
  authority: AuthorityLab,
  discovery: DiscoveryLab,
  calibration: CalibrationLab,
  transfer: TransferLab,
  substitutions: SubstitutionLab,
  memory: MemoryLab,
  retrieval: RetrievalLab,
  validation: ValidationLab,
  reader: ReaderLab,
  merchant: MerchantLab,
  skills: SkillLab,
  challenges: ChallengeLab,
  repeats: RepeatLab,
  completeness: CompletenessLab,
};

export default function Study({ item, api, save, setStudy, Simulation }) {
  const [data, load] = useState(null),
    [error, fail] = useState(""),
    [started, start] = useState(false);
  const View = recordings[item.id];
  useEffect(() => {
    if (!View) return;
    let active = true;
    api("lab-recording", { study: item.id })
      .then((value) => {
        if (active) load(value);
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
        !data && !error ? (
          <p role="status">Loading recording…</p>
        ) : (
          data && (
            <View
              {...data}
              {...{ api, save, setStudy }}
              canRun={item.operations.length > 0}
            />
          )
        )
      ) : item.id === "cycle" ? (
        <CycleLab setStudy={setStudy} />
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
