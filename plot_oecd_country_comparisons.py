#!/usr/bin/env python3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image


category_ORDER = [
    "income tax",
    "employee social security/payroll",
    "employer social security/payroll",
    "VAT",
    "other goods/services tax",
    "recurrent property tax",
    "property/wealth taxes",
    "corporate tax",
    "other",
]
COLORS = {
    "income tax": "#022061",                       # dark blue
    "employee social security/payroll": "#0F52BA", # medium blue
    "employer social security/payroll": "#2a6ffb", # light blue
    "VAT": "#e63032",                               # light red
    "other goods/services tax": "#bf0001",         # dark red
    "recurrent property tax": "#36013f",           # purple
    "property/wealth taxes": "#fcc200",            # yellow
    "corporate tax": "#00b153",                    # green
    "other": "#9e9e9e",                             # grey
}

DISPLAY_LABELS = {
    "income tax": "Income tax",
    "employee social security/payroll": "Employee NI/SS",
    "employer social security/payroll": "Employer NI/SS",
    "VAT": "VAT",  # stays as-is
    "other goods/services tax": "Other goods/services tax",
    "recurrent property tax": "Recurrent property tax",
    "corporate tax": "Corporate tax",
    "property/wealth taxes": "Property/wealth taxes",
    "other": "Other",
}

def main():


    csv_path = "oecd_tax_buckets.csv"
    logo_path = "logo_standard.jpg"
    output_html_path = "oecd_tax_categories.html"
    output_png_path = "oecd_tax_categories.png"
    

    # --- Load & tidy --------------------------------------------------------
    df = pd.read_csv(csv_path)

    # Ensure Country is a column (in case it was saved as index)
    if "Country" not in df.columns:
        # guess: first column might be index named 'Unnamed: 0'
        if "Unnamed: 0" in df.columns:
            df.rename(columns={"Unnamed: 0": "Country"}, inplace=True)
        else:
            # fallback: move current index into a column
            df.reset_index(inplace=True)
            df.rename(columns={"index": "Country"}, inplace=True)
            
    # Rename the OECD row
    df["Country"] = df["Country"].replace({"OECD average country": "OECD average"})


    # Which category columns are actually present?
    category_cols = [c for c in category_ORDER if c in df.columns]
    if not category_cols:
        raise ValueError("No category columns found in CSV. Expected columns like 'income tax', 'VAT', etc.")

    # Compute totals for ordering
    df["Total"] = df[category_cols].sum(axis=1)
    df["IncomePayrollTotal"] = df[
        ["income tax", "employee social security/payroll", "employer social security/payroll"]
    ].sum(axis=1)

    # Two country orders
    country_order_total = df.sort_values("Total", ascending=False)["Country"].tolist()
    country_order_income_payroll = df.sort_values("IncomePayrollTotal", ascending=False)["Country"].tolist()

    # We'll use the country order in the figure
    country_order = df["Country"].tolist()

    # Melt long for Plotly
    long = df.melt(
        id_vars=["Country", "Year", "Total"],
        value_vars=category_cols,
        var_name="category",
        value_name="Value"
    )

    def make_and_save_chart(long, country_order, html_path, png_path, title_text, logo_source):
        fig = px.bar(
            long,
            x="Country",
            y="Value",
            color="category",
            category_orders={"Country": country_order, "category": category_cols},
            color_discrete_map=COLORS
        )

        # Tooltip + bar styling
        fig.update_traces(
            hovertemplate="<b>%{x}</b><br><br>%{fullData.name}: %{y:.1f}%<extra></extra>",
            marker_line_width=0.2,
            marker_line_color="rgba(0,0,0,0.1)",
        )

        # Layout (unchanged from your current settings except title text)
        fig.update_layout(
            barmode="stack",
            template="plotly_white",
            title={
                "text": title_text,
                "x": 0.02, "xanchor": "left",
                "y": 0.98, "yanchor": "top",
                "font": {"size": 22}
            },
            font=dict(family="Arial, Helvetica, sans-serif", size=12),
            yaxis=dict(
                title="Tax revenue (% of GDP)",
                ticksuffix="%",
                gridcolor="rgba(0,0,0,0.08)",
                zerolinecolor="rgba(0,0,0,0.3)"
            ),
            xaxis=dict(
                title="",
                tickangle=-45,
                type="category",
            ),
            margin=dict(l=60, r=260, t=80, b=100),
            hovermode="closest",
            legend=dict(
                title=None,
                traceorder="reversed",  
                orientation="v",
                x=1, xanchor="right",
                y=0.90, yanchor="top",
                bgcolor="rgba(255,255,255,0.7)",
                bordercolor="rgba(0,0,0,0.15)",
                borderwidth=1
            ),
            plot_bgcolor="rgba(250,250,252,1)",
            paper_bgcolor="white",
            bargap=0.15,
        )

        # Logo
        fig.add_layout_image(
            dict(
                source=logo_source,
                xref="paper", yref="paper",
                x=1.0, y=1.0,
                xanchor="right", yanchor="top",
                sizex=0.10, sizey=0.10,
                layer="above"
            )
        )

        # Lightly fade "other"
        for i, trace in enumerate(fig.data):
            if getattr(trace, "name", "") == "other":
                fig.data[i].opacity = 0.85

        # IMPORTANT: apply display labels BEFORE saving
        fig.for_each_trace(lambda t: t.update(name=DISPLAY_LABELS.get(t.name, t.name)))
        
        # Find the total height of the UK bar
        uk_total = df.loc[df["Country"] == "United Kingdom", "Total"].values[0]

        arrow_space = 0.3
        fig.add_annotation(
            x="United Kingdom", y=uk_total + arrow_space,  # arrow tip = top of bar
            ax="United Kingdom", ay=uk_total + 5 + arrow_space,  # arrow tail above the bar
            xref="x", yref="y", axref="x", ayref="y",
            text="",  # no label
            showarrow=True,
            arrowhead=2,      # style of the head
            arrowwidth=6,     # thick shaft
            arrowcolor="red"
        )

        # Save
        fig.write_html(html_path, include_plotlyjs="cdn")
        print(f"Saved interactive HTML: {html_path}")

        fig.write_image(png_path, scale=2, width=1400, height=700)
        print(f"Saved PNG: {png_path}")
            

        return fig



    # Open logo once
    logo_source = Image.open(logo_path)

    title_base = "OECD countries - 2023 tax revenue by category (% of GDP)"

    # 1) Ordered by total tax
    fig1 = make_and_save_chart(
        long=long,
        country_order=country_order_total,
        html_path="oecd_tax_categories_total_tax.html",
        png_path="oecd_tax_categories_total_tax.png",
        title_text=title_base + " — ordered by total tax",
        logo_source=logo_source
    )

    # 2) Ordered by income + employee NI/SS + employer NI/SS
    fig2 = make_and_save_chart(
        long=long,
        country_order=country_order_income_payroll,
        html_path="oecd_tax_categories_income_payroll_total.html",
        png_path="oecd_tax_categories_income_payroll_total.png",
        title_text=title_base + " — ordered by income & payroll taxes",
        logo_source=logo_source
    )

    # Optionally show one of them (or neither)
    fig1.show()
    
    fig2.show()



if __name__ == "__main__":
    main()
