export type ExactNeighborhoodEntry = {
  tmdb_id: number;
  display_title: string;
  original_title: string;
  normalized_compact_title: string;
  script_bucket: string;
  exact_similarity: number;
};

export type ExactNeighborhoodPayload = {
  tmdb_id: number;
  display_title: string;
  original_title: string;
  script_bucket: string;
  similarity_semantics: string;
  top_k: number;
  similarity_floor: number;
  neighbors: ExactNeighborhoodEntry[];
};

export type AppStatus =
  | "loading-index"
  | "loading-region"
  | "idle"
  | "loading-neighborhood"
  | "ready"
  | "empty-neighborhood"
  | "error";
