from __future__ import annotations

import base64

import pandas as pd
import plotly.graph_objects as go

from src.models import ScrapeDiagnostics, ScrapeStatus


def scrape_status_message(diagnostics: ScrapeDiagnostics) -> tuple[str, str]:
  if diagnostics.status == ScrapeStatus.LOGIN_BLOCKED:
    return ("error", diagnostics.message)
  if diagnostics.status == ScrapeStatus.NO_POSTS:
    return ("warning", diagnostics.message)
  if diagnostics.status == ScrapeStatus.PARSE_FAILED:
    return ("error", diagnostics.message)
  if diagnostics.status == ScrapeStatus.PARTIAL:
    return ("warning", diagnostics.message)
  return ("success", diagnostics.message)


def download_data_csv(
  object_to_download: pd.DataFrame,
  download_filename: str,
  download_link_text: str,
) -> str:
  csv_data = object_to_download.to_csv(index=False)
  encoded = base64.b64encode(csv_data.encode()).decode()
  return (
    f'<a href="data:file/txt;base64,{encoded}" '
    f'download="{download_filename}">{download_link_text}</a>'
  )


def visualise_data(df: pd.DataFrame) -> tuple[go.Figure, go.Figure, go.Figure]:
  base_layout = dict(
    plot_bgcolor="#FFF",
    xaxis=dict(title="Date", linecolor="#BCCCDC", showgrid=False),
  )

  fig_react = go.Figure(
    go.Scatter(x=df["Date"], y=df["React"]),
    layout=go.Layout(**base_layout, yaxis=dict(title="React", linecolor="#BCCCDC", showgrid=False)),
  )
  fig_comment = go.Figure(
    go.Scatter(x=df["Date"], y=df["Comment"]),
    layout=go.Layout(**base_layout, yaxis=dict(title="Comment", linecolor="#BCCCDC", showgrid=False)),
  )
  fig_share = go.Figure(
    go.Scatter(x=df["Date"], y=df["Share"]),
    layout=go.Layout(**base_layout, yaxis=dict(title="Share", linecolor="#BCCCDC", showgrid=False)),
  )

  return fig_react, fig_comment, fig_share
