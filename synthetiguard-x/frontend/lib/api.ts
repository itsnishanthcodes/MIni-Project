import axios from "axios";

const baseURL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1/synthesis";

export const api = axios.create({
  baseURL,
  timeout: 120000,
});

export type UploadResponse = {
  dataset_id: string;
  file_name: string;
  rows: number;
  columns: string[];
  preview: Record<string, unknown>[];
};

export type GenerateResponse = {
  run_id: string;
  status: string;
  dataset_id: string;
  dataset_name: string;
  synthetic_data: Record<string, unknown>[];
  drs_score: number;
  drs_breakdown: Record<string, number>;
  validation_metrics: {
    schema_insights: {
      nodes: number;
      edges: number;
      top_central_nodes: { name: string; score: number }[];
      components: string[][];
    };
    validation: {
      correlation: {
        real: Record<string, Record<string, number>>;
        synthetic: Record<string, Record<string, number>>;
      };
      weak_columns: string[];
      passed: boolean;
    };
    memory_insights: {
      case_id: string;
      distance: number;
      payload: Record<string, unknown>;
    }[];
    critic: {
      verdict: string;
      rationale: string;
    };
  };
  explanations: {
    top_features: string[];
    feature_importance: { feature: string; score: number }[];
    row_explanations: { row_index: number; top_contributors: { feature: string; shap_value: number }[] }[];
    narrative: string;
  };
  agent_logs: {
    role: string;
    decision: string;
    reasoning: string;
    confidence: number;
  }[];
};

export type RowExplainResponse = {
  run_id: string;
  row_id: number;
  explanation: {
    row_index: number;
    top_contributors: { feature: string; shap_value: number }[];
    narrative: string;
    llm_explanation: string;
  };
};

export async function uploadDataset(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post<UploadResponse>("/upload", formData);
  return data;
}

export async function generateSynthetic(datasetId: string, targetRows: number) {
  const { data: job } = await api.post<{ job_id: string; status: string }>("/generate", {
    dataset_id: datasetId,
    target_rows: targetRows,
    quality_threshold: 0.8,
  });

  const maxPoll = 360;
  for (let i = 0; i < maxPoll; i += 1) {
    try {
      const { data: state } = await api.get<{ status: string; result?: GenerateResponse; error?: string }>(`/jobs/${job.job_id}`);

      if (state.status === "completed" && state.result) {
        return state.result;
      }
      if (state.status === "failed") {
        throw new Error(state.error || "Generation job failed.");
      }
    } catch (error: unknown) {
      // Keep polling. Transient network/server hiccups should not fail long-running jobs.
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }

  throw new Error("Generation job is still running. Please retry in a moment.");
}

export async function fetchReport(runId: string) {
  const { data } = await api.get(`/report/${runId}`);
  return data;
}

export function getDownloadCsvUrl(runId: string) {
  return `${baseURL}/download/${runId}`;
}

export async function fetchAgentLogs(runId: string) {
  const { data } = await api.get<{ run_id: string; logs: GenerateResponse["agent_logs"] }>(`/agents/logs/${runId}`);
  return data;
}

export async function explainRow(runId: string, rowId: number) {
  const { data } = await api.get<RowExplainResponse>(`/explain/${runId}/${rowId}`);
  return data;
}
