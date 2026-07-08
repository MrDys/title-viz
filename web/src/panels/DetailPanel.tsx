import type { AtlasRegionPayload } from "../map/types";
import type { AppStatus, ExactNeighborhoodPayload } from "../neighborhood/types";

type DetailPanelProps = {
  region: AtlasRegionPayload | null;
  neighborhood: ExactNeighborhoodPayload | null;
  status: AppStatus;
  message: string | null;
  onTitleSelect: (tmdbId: number) => void;
};

function isPlaceholderLabel(label: string | null | undefined): boolean {
  if (!label) {
    return true;
  }
  const normalized = label.trim().toLowerCase();
  return normalized === "latin" || normalized === "unknown" || normalized === "other";
}

export function DetailPanel({ region, neighborhood, status, message, onTitleSelect }: DetailPanelProps) {
  const selectedTitle =
    neighborhood?.display_title ?? (region && !isPlaceholderLabel(region.label) ? region.label : "Atlas Overview");
  const selectedSubtitle =
    neighborhood?.original_title && neighborhood.original_title !== neighborhood.display_title
      ? neighborhood.original_title
      : null;
  const selectedMeta =
    neighborhood
      ? `${neighborhood.neighbors.length.toLocaleString()} related titles in view`
      : region
        ? `${region.node_count.toLocaleString()} titles gathered in this field`
        : "Major title constellations sized by cluster volume";
  const letterboxdUrl = neighborhood ? `https://letterboxd.com/tmdb/${neighborhood.tmdb_id}` : null;

  const nearbyItemsBase = neighborhood
    ? neighborhood.neighbors.map((neighbor) => ({
        id: neighbor.tmdb_id,
        title: neighbor.display_title,
        subtitle: neighbor.original_title !== neighbor.display_title ? neighbor.original_title : null,
      }))
    : region?.nodes.map((node) => ({
        id: node.tmdb_id,
        title: node.display_title,
        subtitle: node.original_title !== node.display_title ? node.original_title : null,
      })) ?? [];
  const nearbyItems = nearbyItemsBase;

  return (
    <section className="detail-rail">
      <section className="panel-card detail-panel detail-selected-card">
        <h2>Selected</h2>
        <p className="detail-title">{selectedTitle}</p>
        {selectedSubtitle ? <p className="detail-subtitle">{selectedSubtitle}</p> : null}
        <p className="detail-meta">{selectedMeta}</p>
        {letterboxdUrl ? (
          <div className="detail-actions">
            <a className="detail-link" href={letterboxdUrl} target="_blank" rel="noreferrer">
              View on Letterboxd
            </a>
          </div>
        ) : null}
        {message ? <p className="detail-message">{message}</p> : null}
        {status === "loading-neighborhood" ? <p className="detail-note">Loading nearby titles.</p> : null}
        {status === "loading-region" ? <p className="detail-note">Loading deeper atlas detail.</p> : null}
      </section>

      {region || neighborhood ? (
        <section className="panel-card detail-panel detail-list-card">
          <h2>{neighborhood ? "Related Titles" : "Constellation Titles"}</h2>
          <ul className="detail-list detail-list-scroll">
            {nearbyItems.length > 0 ? (
              nearbyItems.map((item) => (
                <li key={item.id}>
                <button type="button" className="detail-list-button" onClick={() => onTitleSelect(item.id)}>
                  <div>
                    <strong>{item.title}</strong>
                    {item.subtitle ? <small>{item.subtitle}</small> : null}
                  </div>
                </button>
              </li>
              ))
            ) : (
              <li className="detail-empty">
                <div>
                  <strong>No titles loaded yet</strong>
                  <small>Open a constellation to load titles.</small>
                </div>
              </li>
            )}
          </ul>
        </section>
      ) : null}

      <p className="detail-credit">
        Made with love and TMDB data by{" "}
        <a href="https://github.com/MrDys" target="_blank" rel="noreferrer">
          Sean Hannan
        </a>
        .
      </p>
    </section>
  );
}
