from __future__ import annotations

from typing import Any

import networkx as nx
import pandas as pd

from app.core.config import get_settings


class SchemaGraphService:
    """Infers schema and builds a correlation-based graph."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def infer_schema(self, df: pd.DataFrame) -> list[dict[str, Any]]:
        schema: list[dict[str, Any]] = []
        for column in df.columns:
            series = df[column]
            dtype = str(series.dtype)
            unique_ratio = float(series.nunique(dropna=True)) / max(len(series), 1)
            inferred_type = "categorical"
            if pd.api.types.is_numeric_dtype(series):
                inferred_type = "numerical"
            elif pd.api.types.is_datetime64_any_dtype(series):
                inferred_type = "datetime"
            elif unique_ratio > 0.95:
                inferred_type = "identifier"

            schema.append(
                {
                    "name": column,
                    "dtype": dtype,
                    "inferred_type": inferred_type,
                    "null_ratio": float(series.isna().mean()),
                    "unique_ratio": unique_ratio,
                }
            )
        return schema

    def build_graph_from_df(self, df: pd.DataFrame) -> nx.Graph:
        graph = nx.Graph()
        for col in df.columns:
            graph.add_node(col)

        numeric_df = df.select_dtypes(include=["number"])
        if numeric_df.shape[1] > 1:
            corr = numeric_df.corr(numeric_only=True).fillna(0.0)
            for source in corr.columns:
                for target in corr.columns:
                    if source >= target:
                        continue
                    weight = abs(float(corr.loc[source, target]))
                    if weight >= self.settings.graph_corr_threshold:
                        graph.add_edge(source, target, weight=weight)

        return graph

    def graph_insights(self, graph: nx.Graph) -> dict[str, Any]:
        centrality = nx.degree_centrality(graph) if graph.nodes else {}
        top_nodes = sorted(centrality.items(), key=lambda item: item[1], reverse=True)[:5]
        connected_components = [list(component) for component in nx.connected_components(graph)] if graph.nodes else []

        return {
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
            "top_central_nodes": [{"name": name, "score": score} for name, score in top_nodes],
            "components": connected_components,
        }

    def serialize_graph(self, graph: nx.Graph) -> dict[str, Any]:
        return {
            "nodes": [{"id": node} for node in graph.nodes],
            "edges": [
                {"source": source, "target": target, "weight": float(data.get("weight", 1.0))}
                for source, target, data in graph.edges(data=True)
            ],
        }

    def build_graph(self, metadata: dict[str, Any]) -> nx.DiGraph:
        graph = nx.DiGraph()

        fields = metadata.get("fields", [])
        relations = metadata.get("relations", [])

        for field in fields:
            graph.add_node(field.get("name", "unknown"), dtype=field.get("type", "unknown"))

        for edge in relations:
            source = edge.get("source")
            target = edge.get("target")
            if source and target:
                graph.add_edge(source, target, relation=edge.get("kind", "reference"))

        return graph
