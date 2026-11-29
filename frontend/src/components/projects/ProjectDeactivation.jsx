const deadlineFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

export default function ProjectDeactivation({ project }) {
  if (project.deactivated_at) {
    return (
      <span><strong>Deactivated.</strong> Questionnaire, interview and document access is closed.</span>
    );
  }
  if (!project.expires_at) return null;

  const hasTimezone = /(?:Z|[+-]\d\d:\d\d)$/i.test(project.expires_at);
  const deadline = hasTimezone ? project.expires_at : `${project.expires_at}Z`;
  return (
    <span>
      Scheduled deactivation: <time dateTime={deadline}>{deadlineFormat.format(new Date(deadline))}</time>
    </span>
  );
}
