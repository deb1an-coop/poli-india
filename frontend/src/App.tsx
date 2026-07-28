import { useState } from "react";
import "./App.css";
import DisclaimerBanner from "./components/DisclaimerBanner";
import SearchBar from "./components/SearchBar";
import GraphView from "./components/GraphView";
import MapView from "./components/MapView";
import ProfilePanel from "./components/ProfilePanel";
import JurisdictionPicker from "./components/JurisdictionPicker";
import type { TreeType } from "./api/types";

type ViewMode = "graph" | "map";

function App() {
  const [treeType, setTreeType] = useState<TreeType>("administrative");
  const [viewMode, setViewMode] = useState<ViewMode>("graph");
  const [rootPostId, setRootPostId] = useState<number | null>(null);
  const [rootLabel, setRootLabel] = useState<string | null>(null);
  const [selectedPersonId, setSelectedPersonId] = useState<number | null>(null);
  const [pickerJurisdictionId, setPickerJurisdictionId] = useState<number | null>(null);

  function handleSelectPost(postId: number) {
    setRootPostId(postId);
    // Picking a specific post (e.g. from the map's district picker) only
    // has a visible effect in the graph view, so land the user there.
    setViewMode("graph");
  }

  function resetToTop() {
    setRootPostId(null);
  }

  return (
    <div className="app">
      <header className="app__header">
        <h1>Poli-India -- Indian Government Hierarchy Explorer</h1>
        <SearchBar
          onSelectPost={handleSelectPost}
          onSelectPerson={setSelectedPersonId}
          onSelectJurisdiction={setPickerJurisdictionId}
        />
      </header>

      <DisclaimerBanner />

      <div className="app__toolbar">
        <div className="tree-toggle">
          <button
            className={treeType === "administrative" ? "active admin" : "admin"}
            onClick={() => {
              setTreeType("administrative");
              resetToTop();
            }}
          >
            Administrative (bureaucratic) tree
          </button>
          <button
            className={treeType === "political" ? "active political" : "political"}
            onClick={() => {
              setTreeType("political");
              resetToTop();
            }}
          >
            Political (elected) tree
          </button>
        </div>
        <div className="view-toggle">
          <button
            className={viewMode === "graph" ? "active" : ""}
            onClick={() => setViewMode("graph")}
          >
            Graph view
          </button>
          <button
            className={viewMode === "map" ? "active" : ""}
            onClick={() => setViewMode("map")}
          >
            Map view
          </button>
        </div>
        <div className="app__breadcrumb">
          {rootLabel && (
            <>
              Viewing from: <strong>{rootLabel}</strong>{" "}
              {rootPostId !== null && viewMode === "graph" && (
                <button className="link-button" onClick={resetToTop}>
                  reset to top
                </button>
              )}
            </>
          )}
        </div>
      </div>

      <main className="app__main">
        {viewMode === "graph" ? (
          <GraphView
            treeType={treeType}
            rootPostId={rootPostId}
            onSelectPerson={setSelectedPersonId}
            onRootLabel={setRootLabel}
          />
        ) : (
          <MapView
            treeType={treeType}
            onSelectJurisdiction={setPickerJurisdictionId}
            onRootLabel={setRootLabel}
          />
        )}
        {selectedPersonId !== null && (
          <ProfilePanel
            personId={selectedPersonId}
            onClose={() => setSelectedPersonId(null)}
            onNavigatePost={handleSelectPost}
          />
        )}
      </main>

      {pickerJurisdictionId !== null && (
        <JurisdictionPicker
          jurisdictionId={pickerJurisdictionId}
          onClose={() => setPickerJurisdictionId(null)}
          onSelectPost={handleSelectPost}
        />
      )}
    </div>
  );
}

export default App;
