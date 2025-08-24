import pandas as pd
from collections import defaultdict
from typing import Union, List, Tuple, Optional

# start by downloading all OECD tax data

# --- mapping  -----------------------------------------------------
rev_map = {
    # Income tax
    "1100": ("income tax", "Taxes on income, profits and capital gains of individuals"),
    "1110": ("income tax", "Taxes on income and profits of individuals"),
    "1120": ("property/wealth taxes", "Taxes on capital gains of individuals"),    # note we reclassify this as a property/wealth tax
    "1300": ("income tax", "Unallocable between taxes on income, profits and capital gains of individuals and corporations"),

    # Corporate tax
    "1200": ("corporate tax", "Taxes on income, profits and capital gains of corporations"),
    "1210": ("corporate tax", "Taxes on income and profits of corporations"),
    "1220": ("corporate tax", "Taxes on capital gains of corporations"),

    # Employee SSC
    "2100": ("employee social security/payroll", "Social security contributions (SSC) by employees"),
    "2110": ("employee social security/payroll", "SSC by employees, payroll basis"),
    "2120": ("employee social security/payroll", "SSC by employees, income tax basis"),
    "2300": ("employee social security/payroll", "SSC by self-employed or non-employed"),
    "2310": ("employee social security/payroll", "SSC by self-employed, payroll basis"),
    "2320": ("employee social security/payroll", "SSC by self-employed, income tax basis"),

    # Employer SSC
    "2200": ("employer social security/payroll", "Social security contributions (SSC) by employers"),
    "2210": ("employer social security/payroll", "SSC by employers, payroll basis"),
    "2220": ("employer social security/payroll", "SSC by employers, income tax basis"),

    # Unallocable SSC  (reallocated below)
    "2400": ("other", "SSC unallocable between employees, employers and self-employed"),
    "2410": ("other", "SSC unallocable, payroll basis"),
    "2420": ("other", "SSC unallocable, income tax basis"),

    # Payroll/workforce
    "3000": ("employer social security/payroll", "Taxes on payroll and workforce"),

    # Property / wealth taxes
    "4000": ("property/wealth taxes", "Taxes on property"),
    "4100": ("recurrent property tax", "Recurrent taxes on immovable property"),
    "4110": ("recurrent property tax", "Recurrent taxes on immovable property of households"),
    "4120": ("recurrent property tax", "Recurrent taxes on immovable property paid by agents other than households"),
    "4200": ("property/wealth taxes", "Recurrent taxes on net wealth"),
    "4210": ("property/wealth taxes", "Recurrent taxes on net wealth of individuals"),
    "4220": ("property/wealth taxes", "Recurrent taxes on net wealth of corporations"),
    "4300": ("property/wealth taxes", "Estate, inheritance and gift taxes"),
    "4310": ("property/wealth taxes", "Estate and inheritance taxes"),
    "4320": ("property/wealth taxes", "Gift taxes"),
    "4400": ("property/wealth taxes", "Taxes on financial and capital transactions"),
    "4500": ("property/wealth taxes", "Other non-recurrent taxes on property"),
    "4510": ("property/wealth taxes", "Other non-recurrent taxes on property on net wealth"),
    "4520": ("property/wealth taxes", "Other non-recurrent taxes on property other than on net wealth"),
    "4600": ("property/wealth taxes", "Other recurrent taxes on property"),

    # Goods & services
    "5110": ("other goods/services tax", "General taxes on goods and services"),
    "5111": ("VAT", "Value added taxes (VAT)"),
    "5112": ("other goods/services tax", "Sales taxes"),
    "5113": ("other goods/services tax", "Turnover and other general taxes on goods and services"),
    "5120": ("other goods/services tax", "Taxes on specific goods and services"),
    "5121": ("other goods/services tax", "Excises"),
    "5122": ("other goods/services tax", "Profits of fiscal monopolies"),
    "5123": ("other goods/services tax", "Customs and import duties"),
    "5124": ("other goods/services tax", "Taxes on exports"),
    "5125": ("other goods/services tax", "Taxes on investment goods"),
    "5126": ("other goods/services tax", "Taxes on specific services"),
    "5127": ("other goods/services tax", "Other taxes on international trade and transactions"),
    "5128": ("other goods/services tax", "Other taxes on specific goods and services"),
    "5130": ("other goods/services tax", "Unallocable between general taxes and taxes on specific goods and services"),
    "5200": ("other goods/services tax", "Taxes on use of goods, or on permission to use goods or perform activities"),
    "5210": ("other goods/services tax", "Recurrent taxes on use of goods, or permission to use goods/activities"),
    "5211": ("other goods/services tax", "Recurrent taxes on motor vehicles, paid by households"),
    "5212": ("other goods/services tax", "Recurrent taxes on motor vehicles, paid by others"),
    "5213": ("other goods/services tax", "Recurrent taxes on use of goods, or permission to use, other than motor vehicles"),
    "5220": ("other goods/services tax", "Non-recurrent taxes on use of goods, or on permission to use goods/activities"),
    "5300": ("other goods/services tax", "Unallocable between production/sales taxes and use/permission taxes"),

    # Other taxes (we will treat business-only as corporate; rest remain 'other')
    "6000": ("other", "Other taxes"),
    "6100": ("other", "Other taxes paid solely by business"),
    "6200": ("other", "Other taxes paid by other than business, or unidentifiable"),
}

BUCKET_ORDER = [
    "income tax",
    "employee social security/payroll",
    "employer social security/payroll",
    "VAT",
    "other goods/services tax",
    "recurrent property tax",
    "corporate tax",
    "property/wealth taxes",
    "other",
]

# Code sets
SSC_EMP_CODES  = {"2100","2110","2120","2300","2310","2320"}
SSC_EMPR_CODES = {"2200","2210","2220","3000"}
SSC_UNALLOC    = {"2400","2410","2420"}

def bucket_totals_by_country(year: int, csv_path: str = "oecd_all_data.csv", verbose: bool = True) -> pd.DataFrame:
    df = pd.read_csv(csv_path)

    # Canonical columns
    country_col = "Reference area" if "Reference area" in df.columns else "REF_AREA"
    time_col    = "TIME_PERIOD"
    value_col   = "OBS_VALUE"
    code_col    = "REVENUE_CODE" if "REVENUE_CODE" in df.columns else "Revenue code"
    label_col   = "Revenue category" if "Revenue category" in df.columns else None

    # Filters
    if "Institutional sector" in df.columns:
        m_sector = df["Institutional sector"].eq("General government")
    else:
        m_sector = df["SECTOR"].eq("S13")

    if "Measure" in df.columns:
        m_measure = df["Measure"].eq("Tax revenue")
    else:
        m_measure = df["MEASURE"].eq("TAX_REV")

    if "Unit of measure" in df.columns:
        m_unit = df["Unit of measure"].eq("Percentage of GDP")
    else:
        m_unit = df["UNIT_MEASURE"].eq("PT_B1GQ")

    if "Frequency of observation" in df.columns:
        m_freq = df["Frequency of observation"].eq("Annual")
    else:
        m_freq = df["FREQ"].eq("A")

    df = df[m_sector & m_measure & m_unit & m_freq].copy()
    if df.empty:
        raise ValueError("No rows after filters; check column names/filters.")

    # Types/cleanup
    df[time_col]  = pd.to_numeric(df[time_col], errors="coerce").astype("Int64")
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df[code_col]  = df[code_col].astype(str).str.strip()

    # Only real 4-digit codes; drop missing
    df = df[df[code_col].str.fullmatch(r"\d{4}")]
    df = df.dropna(subset=[value_col, time_col])

    if verbose:
        print(f">>> Non-missing {value_col} after filtering: {int(df[value_col].notna().sum()):,}")

    code_to_bucket = {code: bucket for code, (bucket, _) in rev_map.items()}

    # ----------------- helpers -----------------
    def leaves_for_codes(codes: set[str]) -> set[str]:
        """Drop parents only if children exist this year; otherwise keep parent as leaf."""
        leaves = set(codes)
        # thousands (x000)
        for c in list(codes):
            if c.endswith("000"):
                if any(cc != c and cc[0] == c[0] for cc in codes):
                    leaves.discard(c)
        # hundreds (xy00)
        for c in list(codes):
            if c.endswith("00") and not c.endswith("000"):
                if any(cc.startswith(c[:2]) and cc[2:] != "00" for cc in codes):
                    leaves.discard(c)
        # tens (xyz0)
        for c in list(codes):
            if c.endswith("0") and not c.endswith("00"):
                if any(cc.startswith(c[:3]) and cc[3] != "0" for cc in codes):
                    leaves.discard(c)
        return leaves

    # --- SSC split helpers (unchanged logic) ---
    def ssc_split_for_year(sub: pd.DataFrame, y: int) -> tuple[float,float]:
        sub_y = sub[sub[time_col] == y]
        if sub_y.empty:
            return 0.0, 0.0
        by_code = sub_y.groupby(code_col, as_index=False).agg(v=(value_col,"sum"))
        codes = set(by_code[code_col])
        leaves = leaves_for_codes(codes)
        by_leaf = by_code[by_code[code_col].isin(leaves)]
        emp  = float(by_leaf[by_leaf[code_col].isin(SSC_EMP_CODES)]["v"].sum())
        empr = float(by_leaf[by_leaf[code_col].isin(SSC_EMPR_CODES)]["v"].sum())
        return emp, empr

    def find_ssc_ratio(sub: pd.DataFrame, y: int) -> tuple[float,float,Optional[int],str]:
        cand_years = sorted({int(cy) for cy in sub[time_col].dropna().astype(int) if cy <= y}, reverse=True)
        for yy in cand_years:
            emp, empr = ssc_split_for_year(sub, yy)
            if emp + empr > 0:
                emp_share = emp / (emp + empr)
                return emp_share, 1.0 - emp_share, yy, "from_data"
        return 0.5, 0.5, None, "fallback_50_50"

    # --- infer business share for 'other taxes' (6000) ---
    def other_business_share_for_year(sub: pd.DataFrame, y: int) -> Optional[tuple[float,int]]:
        """
        Return (business_share, year_used) if we can infer it from 6100/6200 in year y.
        """
        sub_y = sub[sub[time_col] == y]
        if sub_y.empty:
            return None
        by_code = sub_y.groupby(code_col, as_index=False).agg(v=(value_col,"sum"))
        codes = set(by_code[code_col])
        leaves = leaves_for_codes(codes)
        by_leaf = by_code[by_code[code_col].isin(leaves)]
        v6100 = float(by_leaf.loc[by_leaf[code_col] == "6100", "v"].sum())
        v6200 = float(by_leaf.loc[by_leaf[code_col] == "6200", "v"].sum())
        if v6100 + v6200 > 0:
            return (v6100 / (v6100 + v6200), y)
        if v6100 > 0 and v6200 == 0:
            return (1.0, y)
        if v6200 > 0 and v6100 == 0:
            return (0.0, y)
        return None

    def find_other_business_share(sub: pd.DataFrame, y: int) -> tuple[float, Optional[int], str]:
        """
        Find business share for 6000 at or before y using 6100/6200.
        If nothing can be inferred, return 0.0 (conservative: leave 6000 in 'other').
        """
        cand_years = sorted({int(cy) for cy in sub[time_col].dropna().astype(int) if cy <= y}, reverse=True)
        for yy in cand_years:
            res = other_business_share_for_year(sub, yy)
            if res is not None:
                share, yr = res
                return share, yr, "from_data"
        return 0.0, None, "no_split"

    # --- Aggregate one year with SSC + 6000/6100 rules ---
    def aggregate_for_year(sub: pd.DataFrame, y: int) -> tuple[dict[str,float], List[Tuple[str,str,float]], List[str]]:
        """
        Returns:
          - bucket_sums
          - list of (code, label, value_in_other) that ended in 'other'
          - info messages about reallocations (for logging)
        """
        msgs: List[str] = []
        sub_y = sub[sub[time_col] == y]
        if sub_y.empty:
            return {}, [], msgs

        by_code = sub_y.groupby(code_col, as_index=False).agg(value=(value_col,"sum"))

        # Labels for logging
        code_to_label: dict[str,str] = {}
        if label_col and label_col in sub_y.columns:
            tmp = sub_y[[code_col, label_col]].dropna().drop_duplicates(subset=[code_col])
            code_to_label.update({str(r[code_col]): str(r[label_col]) for _, r in tmp.iterrows()})
        for c, (_, desc) in rev_map.items():
            code_to_label.setdefault(c, desc)

        codes_present = set(by_code[code_col])
        leaf_codes = leaves_for_codes(codes_present)
        by_leaf = by_code[by_code[code_col].isin(leaf_codes)].copy()

        # 1) Handle SSC unallocables first: remove then reallocate
        unalloc_mask = by_leaf[code_col].isin(SSC_UNALLOC)
        unalloc_total = float(by_leaf.loc[unalloc_mask, "value"].sum())
        by_leaf = by_leaf.loc[~unalloc_mask].copy()

        if unalloc_total > 0:
            emp_share, empr_share, yy_used, mode = find_ssc_ratio(sub, y)
            emp_add  = unalloc_total * emp_share
            empr_add = unalloc_total * empr_share
            msgs.append(
                f"Reallocated SSC unallocable {unalloc_total:.3f} → "
                f"employee {emp_add:.3f}, employer {empr_add:.3f} "
                f"({'year '+str(yy_used) if yy_used else mode})"
            )
        else:
            emp_add = empr_add = 0.0

        # 2) Split out 6000/6100/6200 before mapping to avoid double counting
        val_6000 = float(by_leaf.loc[by_leaf[code_col] == "6000", "value"].sum())
        val_6100 = float(by_leaf.loc[by_leaf[code_col] == "6100", "value"].sum())
        val_6200 = float(by_leaf.loc[by_leaf[code_col] == "6200", "value"].sum())

        # Remove them from the generic mapping frame
        by_leaf = by_leaf[~by_leaf[code_col].isin({"6000","6100","6200"})].copy()

        bucket_sums = defaultdict(float)
        other_components: List[Tuple[str,str,float]] = []

        # 3) Map the remaining leaf codes as usual
        for _, r in by_leaf.iterrows():
            code = str(r[code_col])
            val = float(r["value"])
            bucket = code_to_bucket.get(code, "other")
            if bucket == "other":
                other_components.append((code, code_to_label.get(code, code), val))
            bucket_sums[bucket] += val

        # 4) Add SSC unalloc reallocation to the SSC buckets
        if emp_add or empr_add:
            bucket_sums["employee social security/payroll"] += emp_add
            bucket_sums["employer social security/payroll"] += empr_add

        # 5) BUSINESS 'OTHER TAXES' RULE:
        #    - 6100 (business-only): move entirely to corporate tax
        #    - 6000: split by business share inferred from 6100/6200 (this or prior years)
        #    - 6200: stays in 'other'
        if val_6100 > 0:
            bucket_sums["corporate tax"] += val_6100
            msgs.append(f"Reclassified 6100 {val_6100:.3f} → corporate tax")

        if val_6000 > 0:
            share, yr_share, mode = find_other_business_share(sub, y)
            corp_add = val_6000 * share
            other_add = val_6000 - corp_add
            if corp_add > 0:
                bucket_sums["corporate tax"] += corp_add
            if other_add > 0:
                bucket_sums["other"] += other_add
                # Log the OTHER portion under code '6000'
                other_components.append(("6000", code_to_label.get("6000","Other taxes"), other_add))
            msgs.append(
                f"Reallocated 6000 {val_6000:.3f} (business share {share*100:.1f}%) "
                f"→ corp {corp_add:.3f}, other {other_add:.3f} "
                f"({'year '+str(yr_share) if yr_share else mode})"
            )

        if val_6200 > 0:
            bucket_sums["other"] += val_6200
            other_components.append(("6200", code_to_label.get("6200","Other taxes paid by other than business, or unidentifiable"), val_6200))

        # Sort 'other' items for tidy logs
        other_components.sort(key=lambda t: t[2], reverse=True)
        return dict(bucket_sums), other_components, msgs

    def pick_year_with_nonzero_income_and_corp(sub: pd.DataFrame, target_year: int) -> tuple[int | None, dict[str, float], List[Tuple[str,str,float]], List[str]]:
        """Try latest year ≤ target; if income OR corporate is zero, step back year by year."""
        cand_years = sorted({int(y) for y in sub[time_col].dropna().astype(int) if y <= target_year}, reverse=True)
        chosen: Optional[int] = None
        buckets: dict[str,float] = {}
        other_items: List[Tuple[str,str,float]] = []
        msgs: List[str] = []
        first_try: Optional[int] = cand_years[0] if cand_years else None

        for y in cand_years:
            b, olist, m = aggregate_for_year(sub, y)
            if not b:
                continue
            income = b.get("income tax", 0.0)
            corp   = b.get("corporate tax", 0.0)
            if income > 0 and corp > 0:
                chosen, buckets, other_items, msgs = y, b, olist, m
                if verbose and first_try is not None and y != first_try:
                    print(f"↪︎ Fallback for {sub[country_col].iloc[0]}: {first_try} → {y} (income={income:.3f}, corp={corp:.3f})")
                break
        return chosen, buckets, other_items, msgs

    # ----------------- main loop -----------------
    rows: list[dict[str, Union[int, float, str]]] = []

    for country, sub in df.groupby(country_col):
        used_year, bucket_sums, other_items, msgs = pick_year_with_nonzero_income_and_corp(sub, year)
        if used_year is None:
            continue

        # Log reallocation messages
        for msg in msgs:
            print(f"{country} — {msg}")

        # Neat stdout log for 'other'
        other_total = bucket_sums.get("other", 0.0)
        if verbose and other_total > 0:
            print(f"{country} — using {used_year} | other = {other_total:.3f}% of GDP")
            for code, label, val in other_items:
                if val <= 0:
                    continue
                dots = "." * max(1, 42 - len(code) - len(label[:32]))
                short_label = (label[:31] + "…") if len(label) > 32 else label
                print(f"  • {code:<4}  {short_label} {dots} {val:,.3f}")
            print()

        # Build row
        row = {"Country": str(country), "Year": int(used_year)}
        for b in BUCKET_ORDER:
            row[b] = round(bucket_sums.get(b, 0.0), 6)
        if "other" not in BUCKET_ORDER:
            row["other"] = round(bucket_sums.get("other", 0.0), 6)
        rows.append(row)

    if not rows:
        raise ValueError("No countries produced rows (after fallbacks).")

    out = pd.DataFrame(rows).set_index("Country").sort_index()
    # ensure consistent column order
    for b in BUCKET_ORDER:
        if b not in out.columns:
            out[b] = 0.0
    out = out[["Year"] + BUCKET_ORDER]
    return out


# --- Run & export ------------------------------------------------------------
if __name__ == "__main__":
    df_buckets = bucket_totals_by_country(2024, "oecd_all_data.csv", verbose=True)
    print(df_buckets.head())

    df_buckets.to_csv("oecd_tax_buckets.csv")
    print("Saved to oecd_tax_buckets.csv")
