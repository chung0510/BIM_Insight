export type RevitTab = 'checks'|'classes'|'submissions'|'grades';
export type RevitLocation = {tab:RevitTab;assignmentId?:string;classId?:string;reviewId?:string};

const validId=(value:string|null|undefined)=>value&&/^[a-f0-9]{32}$/.test(value)?value:undefined;
export function readRevitLocation(hash=location.hash):RevitLocation {
  const params=new URLSearchParams(hash.split('?')[1]??'');
  const value=params.get('tab');
  return {tab:value==='classes'||value==='submissions'||value==='grades'?value:'checks',
    assignmentId:validId(params.get('assignment')),classId:validId(params.get('class')),reviewId:validId(params.get('review'))};
}
export function revitHref(value:RevitLocation):string {
  const params=new URLSearchParams({tab:value.tab});
  for(const [key,id] of [['assignment',value.assignmentId],['class',value.classId],['review',value.reviewId]] as const){
    if(validId(id))params.set(key,id!);
  }
  return `#revit65?${params}`;
}
