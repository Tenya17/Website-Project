"""Generate realistic biomedical sample CSV and multi-sheet Excel datasets."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def main() -> None:
    rng = np.random.default_rng(42)
    out_dir = Path(__file__).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # Sheet 1: Clinical Trial Dataset (90 patients, 3 treatment arms, pre/post SBP, CRP, BMI, Sex, Response)
    n_per_group = 30
    groups = ["Control"] * n_per_group + ["Drug_Low"] * n_per_group + ["Drug_High"] * n_per_group
    sex = rng.choice(["Male", "Female"], size=90, p=[0.52, 0.48])

    sbp_pre = np.concatenate(
        [
            rng.normal(148.0, 9.5, n_per_group),
            rng.normal(149.2, 9.0, n_per_group),
            rng.normal(150.1, 10.2, n_per_group),
        ]
    )
    # Treatment effects
    sbp_post = np.concatenate(
        [
            sbp_pre[:30] - rng.normal(2.5, 4.5, n_per_group),
            sbp_pre[30:60] - rng.normal(11.5, 5.0, n_per_group),
            sbp_pre[60:90] - rng.normal(21.0, 5.5, n_per_group),
        ]
    )

    bmi = rng.normal(25.8, 3.6, 90)
    # CRP positively correlated with BMI and lowered by drug
    group_crp_shift = np.array([0.0] * 30 + [-1.1] * 30 + [-2.2] * 30)
    crp = np.clip(0.38 * bmi - 4.2 + group_crp_shift + rng.normal(0, 1.0, 90), 0.3, None)

    # Clinical response (categorical, strongly associated with Treatment)
    resp_probs = [0.22] * 30 + [0.58] * 30 + [0.85] * 30
    response = [
        "Responder" if rng.random() < p else "Non-Responder"
        for p in resp_probs
    ]

    # Binary Treatment_Arm (for convenient 2x2 Chi-square & 2-group Independent t-test)
    arm_binary = ["Placebo"] * 30 + ["Active_Drug"] * 60

    df_clinical = pd.DataFrame(
        {
            "Patient_ID": [f"PT{i:03d}" for i in range(1, 91)],
            "Treatment": groups,
            "Arm_Binary": arm_binary,
            "Sex": sex,
            "Response": response,
            "BMI": np.round(bmi, 2),
            "SBP_Pre": np.round(sbp_pre, 1),
            "SBP_Post": np.round(sbp_post, 1),
            "CRP_mgL": np.round(crp, 2),
        }
    )

    # Intentionally introduce realistic missing values for testing preprocessing
    df_clinical.loc[[4, 37, 72], "SBP_Post"] = np.nan
    df_clinical.loc[[12, 55], "CRP_mgL"] = np.nan
    df_clinical.loc[[20], "BMI"] = np.nan

    csv_path = out_dir / "sample_biostat_data.csv"
    df_clinical.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # Sheet 2: Small Lab Assay (2x2 Chi-square & two-group biomarker)
    df_assay = pd.DataFrame(
        {
            "Sample_ID": [f"S{i:02d}" for i in range(1, 41)],
            "Genotype": ["WildType"] * 20 + ["Mutant"] * 20,
            "Outcome": ["Positive"] * 5 + ["Negative"] * 15 + ["Positive"] * 14 + ["Negative"] * 6,
            "Expression_Level": np.round(
                np.concatenate([rng.normal(4.2, 0.8, 20), rng.normal(7.5, 1.3, 20)]), 3
            ),
        }
    )

    xlsx_path = out_dir / "sample_biostat_workbook.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df_clinical.to_excel(writer, sheet_name="Clinical_Trial", index=False)
        df_assay.to_excel(writer, sheet_name="Biomarker_Assay", index=False)

    print(f"Generated {csv_path} ({len(df_clinical)} rows) and {xlsx_path} (2 sheets).")


if __name__ == "__main__":
    main()
