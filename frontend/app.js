// React app written without JSX so it runs as plain JS.

const e = React.createElement;
const useState = React.useState;
const useEffect = React.useEffect;

function App() {
  const [locations, setLocations] = useState([]);
  const [loadingLocations, setLoadingLocations] = useState(true);
  const [location, setLocation] = useState("");
  const [minRating, setMinRating] = useState("");
  const [cuisines, setCuisines] = useState("");
  const [minCost, setMinCost] = useState("");
  const [maxCost, setMaxCost] = useState("");
  const [useLlm, setUseLlm] = useState(true);
  const [limit, setLimit] = useState(5);
  const [status, setStatus] = useState("");
  const [statusClass, setStatusClass] = useState("status");
  const [data, setData] = useState(null);

  useEffect(function () {
    async function loadLocations() {
      try {
        const resp = await fetch("/locations");
        if (!resp.ok) throw new Error("Failed to load locations");
        const locs = await resp.json();
        setLocations(locs);
      } catch (err) {
        console.warn("Could not load locations for dropdown", err);
      } finally {
        setLoadingLocations(false);
      }
    }
    loadLocations();
  }, []);

  async function handleSubmit(ev) {
    ev.preventDefault();
    setStatus("Fetching recommendations...");
    setStatusClass("status");
    setData(null);

    const payload = buildPayload();

    try {
      const resp = await fetch("/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        const text = await resp.text();
        throw new Error("HTTP " + resp.status + ": " + text);
      }
      const json = await resp.json();
      setData(json);
      const llm = json.llm_recommendations || [];
      const raw = json.raw_recommendations || [];
      if ((json.used_llm && llm.length) || raw.length) {
        setStatus("Recommendations ready.");
        setStatusClass("status success");
      } else {
        setStatus(
          "No recommendations returned. Try relaxing filters (lower min rating, wider location, or cost range)."
        );
        setStatusClass("status");
      }
    } catch (err) {
      console.error(err);
      setStatus("Error fetching recommendations. Check console for details.");
      setStatusClass("status error");
    }
  }

  function buildPayload() {
    const min_rating = minRating === "" ? null : parseFloat(minRating);
    const min_cost_for_two =
      minCost === "" ? null : parseInt(minCost, 10) || null;
    const max_cost_for_two =
      maxCost === "" ? null : parseInt(maxCost, 10) || null;
    const cuisines_list =
      cuisines.trim() === ""
        ? null
        : cuisines
            .split(",")
            .map(function (c) {
              return c.trim();
            })
            .filter(Boolean);
    return {
      location: location || null,
      min_rating: min_rating,
      cuisines: cuisines_list,
      min_cost_for_two: min_cost_for_two,
      max_cost_for_two: max_cost_for_two,
      use_llm: useLlm,
      limit: limit || 5,
    };
  }

  function renderResults() {
    if (!data) return null;
    const llm = data.llm_recommendations || [];
    const raw = data.raw_recommendations || [];

    if (!data.used_llm && raw.length === 0) {
      return e(
        "div",
        null,
        "No recommendations found for your criteria. Try relaxing filters."
      );
    }

    const children = [];

    if (data.used_llm && llm.length > 0) {
      children.push(
        e(
          "div",
          { key: "llm-title", className: "result-section-title" },
          "Top picks (AI-enhanced):"
        ),
        e(
          "ul",
          { key: "llm-list", className: "result-list" },
          llm.map(function (r, idx) {
            return e(ResultItem, {
              key: "llm-" + idx,
              r: r,
              index: idx,
              showWhy: true,
            });
          })
        )
      );
    }

    if (raw.length > 0) {
      children.push(
        e(
          "div",
          { key: "raw-title", className: "result-section-title" },
          "Other matches:"
        ),
        e(
          "ul",
          { key: "raw-list", className: "result-list" },
          raw.map(function (r, idx) {
            return e(ResultItem, {
              key: "raw-" + idx,
              r: r,
              index: idx,
              showWhy: false,
            });
          })
        )
      );
    }

    return e(React.Fragment, null, children);
  }

  return e(
    "div",
    { className: "page" },
    e(
      "header",
      { className: "header" },
      e("h1", null, "AI Restaurant Recommendation"),
      e(
        "p",
        null,
        "Enter your preferences and get smart, AI-ranked options."
      )
    ),
    e(
      "main",
      { className: "main" },
      e(
        "section",
        { className: "card" },
        e(
          "form",
          {
            onSubmit: handleSubmit,
          },
          e(
            "div",
            { className: "field" },
            e("label", { htmlFor: "location" }, "Location / Area"),
            e(
              "select",
              {
                id: "location",
                value: location,
                onChange: function (ev) {
                  setLocation(ev.target.value);
                },
              },
              e(
                "option",
                { value: "" },
                loadingLocations ? "Loading locations..." : "Any location"
              ),
              locations.map(function (loc) {
                return e(
                  "option",
                  { key: loc, value: loc },
                  loc
                );
              })
            )
          ),
          e(
            "div",
            { className: "field" },
            e("label", { htmlFor: "minRating" }, "Minimum Rating"),
            e("input", {
              id: "minRating",
              type: "number",
              min: "0",
              max: "5",
              step: "0.1",
              placeholder: "e.g. 4.0",
              value: minRating,
              onChange: function (ev) {
                setMinRating(ev.target.value);
              },
            })
          ),
          e(
            "div",
            { className: "field" },
            e(
              "label",
              { htmlFor: "cuisines" },
              "Cuisines (comma separated, optional)"
            ),
            e("input", {
              id: "cuisines",
              type: "text",
              placeholder: "e.g. Chinese, North Indian",
              value: cuisines,
              onChange: function (ev) {
                setCuisines(ev.target.value);
              },
            })
          ),
          e(
            "div",
            { className: "field field-row" },
            e(
              "div",
              null,
              e("label", { htmlFor: "minCost" }, "Min Cost for Two"),
              e("input", {
                id: "minCost",
                type: "number",
                min: "0",
                step: "50",
                placeholder: "e.g. 500",
                value: minCost,
                onChange: function (ev) {
                  setMinCost(ev.target.value);
                },
              })
            ),
            e(
              "div",
              null,
              e("label", { htmlFor: "maxCost" }, "Max Cost for Two"),
              e("input", {
                id: "maxCost",
                type: "number",
                min: "0",
                step: "50",
                placeholder: "e.g. 1500",
                value: maxCost,
                onChange: function (ev) {
                  setMaxCost(ev.target.value);
                },
              })
            )
          ),
          e(
            "div",
            { className: "field field-row" },
            e(
              "label",
              { className: "checkbox" },
              e("input", {
                id: "useLlm",
                type: "checkbox",
                checked: useLlm,
                onChange: function (ev) {
                  setUseLlm(ev.target.checked);
                },
              }),
              e("span", null, "Use AI (Groq) for explanations")
            ),
            e(
              "div",
              { className: "limit-field" },
              e("label", { htmlFor: "limit" }, "Limit"),
              e("input", {
                id: "limit",
                type: "number",
                min: "1",
                max: "20",
                value: limit,
                onChange: function (ev) {
                  var v = parseInt(ev.target.value || "5", 10);
                  setLimit(v);
                },
              })
            )
          ),
          e(
            "button",
            { type: "submit", className: "btn-primary" },
            "Get Recommendations"
          )
        )
      ),
      e(
        "section",
        { className: "card results" },
        e("h2", null, "Results"),
        e("div", { className: statusClass }, status),
        e("div", { id: "results" }, renderResults())
      )
    ),
    e(
      "footer",
      { className: "footer" },
      e(
        "span",
        null,
        "Phase 6 React UI \u00b7 Powered by Groq + Hugging Face"
      )
    )
  );
}

function ResultItem(props) {
  var r = props.r;
  var index = props.index;
  var showWhy = !!props.showWhy;
  var metaParts = [];
  if (typeof r.rating === "number") {
    metaParts.push("rating " + r.rating.toFixed(1));
  }
  if (typeof r.cost_for_two === "number") {
    metaParts.push("cost for two \u20b9" + r.cost_for_two);
  }
  if (r.cuisines) {
    metaParts.push(r.cuisines);
  }
  if (r.location) {
    metaParts.push(r.location);
  }

  return e(
    "li",
    { className: "result-item" },
    e(
      "div",
      { className: "result-name" },
      index + 1,
      ". ",
      r.name
    ),
    metaParts.length > 0 &&
      e(
        "div",
        { className: "result-meta" },
        metaParts.join(" | ")
      ),
    showWhy &&
      r.explanation &&
      e(
        "div",
        { className: "result-explanation" },
        r.explanation
      )
  );
}

var rootElement = document.getElementById("root");
var root = ReactDOM.createRoot(rootElement);
root.render(e(App));

