export type AtlasRegionManifestEntry = {
  cluster_id: string;
  label: string;
  node_count: number;
  path: string;
};

export type AtlasManifestPayload = {
  family: "multiscale-map";
  overview: {
    path: string;
    scale: "coarse";
    cluster_count?: number;
    min_node_count?: number;
  };
  region_count?: number;
  regions?: AtlasRegionManifestEntry[];
};

export type AtlasOverviewCluster = {
  cluster_id: string;
  label: string;
  node_count: number;
  centroid: {
    x: number;
    y: number;
  };
  bounds: {
    min_x: number;
    max_x: number;
    min_y: number;
    max_y: number;
  };
  path: string;
};

export type AtlasOverviewPayload = {
  family: "multiscale-map-overview";
  scale: "coarse";
  min_node_count?: number;
  total_cluster_count?: number;
  clusters: AtlasOverviewCluster[];
};

export type AtlasRegionNode = {
  tmdb_id: number;
  display_title: string;
  original_title: string;
  script_bucket: string;
  popularity: number;
  neighbor_count: number;
  x: number;
  y: number;
};

export type AtlasRegionPayload = {
  family: "multiscale-map-region";
  scale: "fine";
  cluster_id: string;
  label: string;
  node_count: number;
  nodes: AtlasRegionNode[];
};
