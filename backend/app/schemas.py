from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------

class PatientRegister(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8)
    age: int = Field(gt=0, lt=130)
    gender: str
    phone: str = Field(min_length=1)


class PatientRegisterResponse(BaseModel):
    ehrId: str
    message: str = "Account created successfully"


class LoginRequest(BaseModel):
    # Email always works. Patients may also use their EHR ID; hospital staff may
    # also use their hospital's code (e.g. HOSP-HYD-001).
    identifier: str = Field(min_length=1)
    password: str
    role: str = Field(pattern="^(patient|hospital|admin)$")


class UserSummary(BaseModel):
    id: int
    name: str
    email: str
    role: str
    ehrId: str | None = None
    hospitalId: int | None = None
    hospitalName: str | None = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    token: str
    tokenType: str = "bearer"
    expiresIn: int
    user: UserSummary


# ---------- Patient ----------

class PatientProfile(BaseModel):
    name: str
    ehrId: str
    age: int | None
    gender: str | None
    phone: str | None
    bloodType: str | None
    lastVisit: str | None


class MedicationOut(BaseModel):
    name: str
    dose: str
    frequency: str


class PatientOverview(BaseModel):
    totalReports: int
    hospitalVisits: int
    diagnoses: list[str]
    medications: list[MedicationOut]


class ReportAnalysis(BaseModel):
    status: str  # pending | done | failed | none
    diagnosis: str | None = None
    medications: list[MedicationOut] = []
    summary: str | None = None
    confidence: dict[str, str] | None = None  # {diagnosis, medications, dates} -> High/Medium/Low
    labValues: list[dict] | None = None  # [{name, value, value2, unit}]
    error: str | None = None
    verifiedBy: str | None = None
    verifiedAt: datetime | None = None


class ReportOut(BaseModel):
    id: int
    name: str
    hospital: str
    reportType: str
    reportDate: date
    uploadedAt: datetime
    analysis: ReportAnalysis | None = None

    class Config:
        from_attributes = True


class TimelineEvent(BaseModel):
    id: str
    year: int
    hospital: str
    doctorName: str
    department: str
    diagnosis: str
    details: str | None
    visitDate: date
    recordedAt: datetime
    source: str = "hospital"  # "hospital" (staff-recorded visit) | "report" (patient-uploaded, AI-read)
    origin: str = "Hospital-entered record"
    verified: bool = True

    class Config:
        from_attributes = True


class PatientProfileUpdate(BaseModel):
    phone: str | None = None
    bloodType: str | None = None


class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str = Field(min_length=8)


class NotificationOut(BaseModel):
    id: int
    message: str
    isRead: bool
    createdAt: datetime

    class Config:
        from_attributes = True


class NotificationsResponse(BaseModel):
    notifications: list[NotificationOut]
    unreadCount: int


# ---------- Hospital ----------

class HospitalStats(BaseModel):
    patientsRegistered: int
    reportsAnalyzed: int
    activeVisits: int


class PatientLookupResult(BaseModel):
    name: str
    ehrId: str
    age: int | None
    bloodType: str | None
    medicalHistory: list[TimelineEvent]
    reports: list[ReportOut] = []


class VisitCreate(BaseModel):
    ehrId: str
    doctorName: str = Field(min_length=1)
    department: str = Field(min_length=1)
    diagnosis: str = Field(min_length=1)
    clinicalNotes: str | None = None
    medications: str | None = None
    visitDate: date | None = None


class RecentVisit(BaseModel):
    patientName: str
    ehrId: str
    lastVisit: date
    status: str


# ---------- Doctors & Departments ----------

class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1)


class DepartmentOut(BaseModel):
    id: int
    name: str
    isActive: bool
    doctorCount: int


class DoctorCreate(BaseModel):
    fullName: str = Field(min_length=1)
    specialization: str | None = None
    departmentId: int | None = None


class DoctorUpdate(BaseModel):
    fullName: str | None = None
    specialization: str | None = None
    departmentId: int | None = None
    isActive: bool | None = None


class DoctorOut(BaseModel):
    id: int
    fullName: str
    specialization: str | None
    departmentId: int | None
    departmentName: str | None
    isActive: bool
    appointmentsToday: int
    appointmentsUpcoming: int


# ---------- Appointments ----------

class AppointmentCreate(BaseModel):
    ehrId: str = Field(min_length=1)
    doctorName: str = Field(min_length=1)
    department: str = Field(min_length=1)
    scheduledDate: date
    scheduledTime: time
    reason: str | None = None


class AppointmentReschedule(BaseModel):
    scheduledDate: date
    scheduledTime: time


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(completed|cancelled|no_show)$")
    notes: str | None = None


class AppointmentOut(BaseModel):
    id: int
    patientName: str
    ehrId: str
    hospitalName: str
    doctorName: str
    department: str
    reason: str | None
    notes: str | None
    scheduledDate: date
    scheduledTime: time
    status: str
    createdAt: datetime

    class Config:
        from_attributes = True


# ---------- Admin ----------

class SystemStats(BaseModel):
    totalPatients: int
    totalHospitals: int
    totalReports: int
    systemLoadPercent: int
    apiResponseTimeMs: int
    databaseLoadPercent: int
    storageUsedPercent: int


class HospitalProvision(BaseModel):
    name: str = Field(min_length=1)
    location: str = Field(min_length=1)
    staffEmail: EmailStr
    staffPassword: str | None = None


class HospitalProvisionResponse(BaseModel):
    id: int
    name: str
    location: str
    hospitalCode: str
    staffEmail: str
    staffPassword: str


class PatientAdminOut(BaseModel):
    id: int
    name: str
    ehrId: str
    email: str
    phone: str | None
    age: int | None
    gender: str | None
    bloodType: str | None
    isActive: bool
    hospitalsVisited: int
    reportsUploaded: int
    registeredAt: datetime


class HospitalOut(BaseModel):
    id: int
    name: str
    location: str
    hospitalCode: str
    isActive: bool
    patients: int


class ReportsStatus(BaseModel):
    processed: int
    inProgress: int
    successful: int
    failed: int


class MonthlyGrowth(BaseModel):
    month: str
    patients: int
    reports: int
    hospitals: int


class GeminiKeyStatus(BaseModel):
    isSet: bool
    maskedKey: str | None = None
    source: str  # "database" | "environment" | "none"


class GeminiKeyUpdate(BaseModel):
    apiKey: str = Field(min_length=10)


# ---------- Patient Intelligence Brief ----------

class AllergyCreate(BaseModel):
    allergen: str = Field(min_length=1)
    notes: str | None = None


class AllergyOut(BaseModel):
    allergen: str
    hospital: str
    recordedAt: datetime


class EvidenceRefOut(BaseModel):
    label: str
    hospital: str
    date: str
    timelineEventId: str | None = None


class RecentChangeOut(BaseModel):
    type: str
    description: str
    evidence: list[EvidenceRefOut]


class PotentialConcernOut(BaseModel):
    type: str
    description: str
    evidence: list[EvidenceRefOut]
    status: str


class InformationGapOut(BaseModel):
    description: str


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class RagEvidenceOut(BaseModel):
    id: str
    label: str
    hospital: str
    date: str
    timelineEventId: str | None = None


class RagAnswerOut(BaseModel):
    answer: str
    evidence: list[RagEvidenceOut]
    grounded: bool
    warning: str | None = None


class TrendPointOut(BaseModel):
    value: float
    value2: float | None = None
    date: str
    hospital: str
    source: str
    timelineEventId: str | None = None


class MetricSeriesOut(BaseModel):
    metric: str
    label: str
    unit: str
    trendNote: str | None = None
    points: list[TrendPointOut]


class GraphNodeOut(BaseModel):
    id: str
    type: str
    label: str
    date: str | None = None


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    relation: str


class PatientGraphOut(BaseModel):
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]


# ---------- Health Knowledge Graph (interactive UI) ----------

class KnowledgeGraphNodeOut(BaseModel):
    id: str
    type: str
    label: str
    date: str | None = None
    meta: dict = {}


class KnowledgeGraphEdgeOut(BaseModel):
    source: str
    target: str
    relation: str


class KnowledgeGraphOut(BaseModel):
    nodes: list[KnowledgeGraphNodeOut]
    edges: list[KnowledgeGraphEdgeOut]
    insights: list[str]


class GraphOccurrenceOut(BaseModel):
    label: str
    type: str
    date: str
    hospital: str | None = None


class GraphBetweenEventOut(BaseModel):
    label: str
    type: str
    date: str
    hospital: str | None = None


class ConsentOut(BaseModel):
    hospitalId: int
    hospitalName: str
    shareDiagnoses: bool
    shareMedications: bool
    shareAllergies: bool
    shareReports: bool
    shareFullHistory: bool
    expiresAt: str | None = None
    isCustomized: bool
    isExpired: bool


class ConsentUpdate(BaseModel):
    shareDiagnoses: bool = True
    shareMedications: bool = True
    shareAllergies: bool = True
    shareReports: bool = True
    shareFullHistory: bool = True
    expiresAt: datetime | None = None


class AuditLogOut(BaseModel):
    id: int
    actorLabel: str
    action: str
    createdAt: datetime


class PatientBriefOut(BaseModel):
    diagnoses: list[str]
    currentMedications: list[MedicationOut]
    allergies: list[AllergyOut]
    recentVisitsCount: int
    hospitalsInvolved: list[str]
    recentChanges: list[RecentChangeOut]
    potentialConcerns: list[PotentialConcernOut]
    informationGaps: list[InformationGapOut]
    generatedAt: datetime
