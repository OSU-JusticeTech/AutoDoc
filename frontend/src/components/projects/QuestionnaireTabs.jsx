import { useRef } from "react";

export default function QuestionnaireTabs({ sectionNames, selectedSection, disabled, onSelect, children }) {
  const tabRefs = useRef({});

  function handleTabKeyDown(event, index) {
    let nextIndex = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % sectionNames.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + sectionNames.length) % sectionNames.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = sectionNames.length - 1;
    }

    if (nextIndex === null) {
      return;
    }

    event.preventDefault();
    const nextSection = sectionNames[nextIndex];
    onSelect(nextSection);
    requestAnimationFrame(() => tabRefs.current[nextSection]?.focus());
  }

  return (
    <>
      <div aria-label="Questionnaire sections" className="autodoc-questionnaire-tabs" role="tablist">
        {sectionNames.map((sectionName, index) => {
          const isSelected = sectionName === selectedSection;
          const tabId = `questionnaire-tab-${index}`;

          return (
            <button
              aria-controls="questionnaire-panel"
              aria-selected={isSelected}
              className="autodoc-questionnaire-tab"
              disabled={disabled}
              id={tabId}
              key={sectionName}
              onClick={() => onSelect(sectionName)}
              onKeyDown={(event) => handleTabKeyDown(event, index)}
              ref={(element) => { tabRefs.current[sectionName] = element; }}
              role="tab"
              tabIndex={isSelected ? 0 : -1}
              type="button"
            >
              {sectionName}
            </button>
          );
        })}
      </div>
      <div
        aria-labelledby={`questionnaire-tab-${sectionNames.indexOf(selectedSection)}`}
        className="autodoc-questionnaire-tab-panel"
        id="questionnaire-panel"
        tabIndex={0}
        role="tabpanel"
      >
        {children}
      </div>
    </>
  );
}
