// The 18 model features, in the order they are displayed.
// `softMax` only triggers a non-blocking hint. The backend accepts any finite, non-negative value.

export const METRIC_GROUPS = [
  { id: 'size', title: 'Size and complexity', description: 'How large and branch-heavy the class is.' },
  { id: 'coupling', title: 'Coupling', description: 'How strongly the class depends on other classes.' },
  { id: 'cohesion', title: 'Cohesion', description: 'How closely related the class’s methods are.' },
  { id: 'inheritance', title: 'Inheritance and encapsulation', description: 'Class hierarchy position and data hiding.' },
]

export const METRICS = [
  { key: 'loc', group: 'size', name: 'Lines of code', help: 'Lines of code in the class.' },
  { key: 'amc', group: 'size', name: 'Average method complexity', help: 'Average size of the class’s methods.' },
  { key: 'avg_cc', group: 'size', name: 'Average cyclomatic complexity', help: 'Mean cyclomatic complexity across the class’s methods.' },
  { key: 'max_cc', group: 'size', name: 'Maximum cyclomatic complexity', help: 'Cyclomatic complexity of the most complex method.' },
  { key: 'npm', group: 'size', name: 'Public methods', help: 'Number of public methods.' },

  { key: 'cbo', group: 'coupling', name: 'Coupling between objects', help: 'Number of other classes coupled to this class.' },
  { key: 'ce', group: 'coupling', name: 'Efferent coupling', help: 'Number of classes this class depends on.' },
  { key: 'rfc', group: 'coupling', name: 'Response for a class', help: 'Methods that can run in response to a message to the class.' },
  { key: 'ic', group: 'coupling', name: 'Inheritance coupling', help: 'Parent classes this class is coupled to.' },
  { key: 'cbm', group: 'coupling', name: 'Coupling between methods', help: 'New or redefined methods coupled to inherited methods.' },
  { key: 'moa', group: 'coupling', name: 'Measure of aggregation', help: 'Fields whose type is a user-defined class.' },

  { key: 'lcom', group: 'cohesion', name: 'Lack of cohesion of methods', help: 'CK definition. Higher means less cohesive.' },
  { key: 'lcom3', group: 'cohesion', name: 'Lack of cohesion (LCOM3)', help: 'Normalised variant. Usually 0 to 2.', softMax: 2 },
  { key: 'cam', group: 'cohesion', name: 'Cohesion among methods', help: 'Based on parameter types. 0 to 1, higher is more cohesive.', softMax: 1 },

  { key: 'dit', group: 'inheritance', name: 'Depth of inheritance tree', help: 'Levels of ancestors above the class.' },
  { key: 'noc', group: 'inheritance', name: 'Number of children', help: 'Number of direct subclasses.' },
  { key: 'mfa', group: 'inheritance', name: 'Functional abstraction', help: 'Share of inherited methods. 0 to 1.', softMax: 1 },
  { key: 'dam', group: 'inheritance', name: 'Data access metric', help: 'Share of private or protected fields. 0 to 1.', softMax: 1 },
]

export const METRIC_KEYS = METRICS.map((m) => m.key)

// Illustrative input for demos. These values do not come from a real class.
export const EXAMPLE_VALUES = {
  dit: 1, noc: 0, cbo: 3, rfc: 5, lcom: 10, ce: 2, npm: 4, lcom3: 1, loc: 50,
  dam: 1, moa: 0, mfa: 0, cam: 0.5, ic: 1, cbm: 0, amc: 10, max_cc: 3, avg_cc: 1.5,
}