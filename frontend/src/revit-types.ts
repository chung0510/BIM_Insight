export type RevitPage<T> = {items:T[];total:number;offset:number;limit:number};
export type RevitCriterion = {
  id:string;title:string;group:string;mode:'automatic'|'manual';max_points:number;
  requirement?:string;rationale?:string;limitation?:string;
  scoring_levels?:{fraction:number;description:string}[];
};
export type RevitProfile = {id:string;version:string;title:string;sha256:string;scope:string;disclaimer:string;criteria:RevitCriterion[];plan_profile_alias?:string;interchange_versions?:string[];assignment_template?:{id:string;version:string;available:boolean;sha256?:string;title?:string}};
export type RevitStatus = {configured:boolean;available:boolean;mode:string;error?:string|null;profile_id:string;profile_version:string};
export type RevitNativeStatus = {available:boolean;local_only:boolean;code:string};
export type RevitAutomaticOverride = {id:string;points:number;note:string;evidence_ids:string[]};
export type RevitResult = RevitCriterion & {status:string;points:number|null;measured?:unknown;evidence:unknown[];assessment_reason?:string;assessment_note?:string;review_note?:string;override?:{original_points:number|null;original_status:string;note:string;evidence_ids:string[]}};
export type RevitFile = {id:string;name:string;kind:string;size_bytes:number;sha256:string;storage?:string;sync_status?:string};
export type RevitReview = {
  id:string;file_name:string;created_at:string;source_sha256:string;source_matched:boolean;
  rubric_id:string;rubric_version:string;rubric_sha256:string;
  summary:{automatic_earned:number;automatic_assessed_max:number;automatic_assessed:number;manual_pending:number;total_points:number|null};
  criteria:RevitResult[];local_manual_reviews:unknown[];files:RevitFile[];owner_id:string;trust:string;
  input_schema_version?:string;assignment_conformance?:{template_verified:boolean;scope_ready:boolean;physical_scope_verified:boolean;issues:string[]};
  delegated_assessment?:Pick<RevitGrade,'summary'|'criteria'|'manual_scores'>&{authority:string;reviewers:string[];expert_accepted:false;awaiting_instructor:false};
};
export type RevitAssignment = {
  id:string;title:string;instructions:string;class_id:string;require_template?:boolean;origin?:'practice';
  class_context?:{id:string;code:string;name:string;term:string;archived:boolean};
  teacher_id:string;teacher_name:string;due_at:string|null;created_at:string;rubric_id:string;rubric_version:string;
};
export type RevitManualScore = {id:string;points:number|null;note:string};
export type RevitGrade = {
  id:string;revision:number;published:boolean;feedback:string;manual_scores:RevitManualScore[];criteria:RevitResult[];automatic_overrides?:RevitAutomaticOverride[];
  summary:{earned:number;assessed_max:number;assessed_count:number;complete:boolean;total_points:number|null};
  reviewer_name:string;created_at:string;
};
export type RevitSubmission = {
  id:string;assignment_id:string;assignment_title:string;class_id:string;student_id:string;student_name:string;
  review_id:string;file_name:string;attempt:number;late:boolean;created_at:string;grade:RevitGrade|null;
};
export type RevitSubmissionDetail = {submission:RevitSubmission;review:RevitReview;grade:RevitGrade|null};
type RevitOverviewStats = {
  counts:{passed:number;partial:number;failed:number;pending:number};
  score:{earned:number;assessed_max:number;assessed_count:number;total_points:number|null};
};
export type RevitOverview = RevitOverviewStats & {
  criterion_count:number;assessment:{kind:string;label:string;grade_id:string|null};
  criteria:Pick<RevitResult,'id'|'title'|'group'|'mode'|'status'|'points'|'max_points'|'override'>[];
  groups:(RevitOverviewStats&{group:string;criterion_count:number})[];
  strength_ids:string[];improvement_ids:string[];pending_ids:string[];priority_ids:string[];
};
export type RevitAnalysis = {
  analysis_type?:'criteria'|'overall';overview?:RevitOverview;
  id:string;proposal:{summary:string;findings:{criterion_id:string;observation:string;suggestion:string;evidence_ids:string[]}[];limitations:string[];requires_review:boolean};
  model:{id:string;fine_tuned:boolean;revision?:string;adapter?:{name:string;scope:string;training_examples?:number;selected_training_examples?:number;training_report_sha256?:string}|null};created_at:string;metrics?:{elapsed_seconds?:number};
  knowledge?:{version:string;sha256:string;sources:{id:string;title:string;url:string;source_id:string;accessed_on:string}[]};
  guidance?:{version:string;signature:string;source_signature:string;criteria:RevitCriterionGuidance[]};
};

export type RevitRuleFeedback = {
  proposal:RevitAnalysis['proposal'];guidance:NonNullable<RevitAnalysis['guidance']>;
  model:{id:string;kind:'rule';fine_tuned:false;version:string};persisted:false;created_at:string;
};

export type RevitCriterionGuidance = {
  id:string;title:string;status:string;mode:'automatic'|'manual';
  measured:number|null;threshold:number;comparison:'minimum'|'maximum'|'equal';
  shortfall:number|null;excess:number|null;unit:string;requirement:string;
  evidence_scope:string;fix_steps:string[];verification:string;
};
