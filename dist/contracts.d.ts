export interface Lead {id:number;name:string;phone:string;initials:string;project:string;budget:string;source:string;status:string;rep:string;activity:string;location:string;bhk:string;purpose:string;timeline:string;unread:number}
export interface BackendResult<T> {data:T;requestId:string}
export type EntityId = string | number;
export type OwnershipState = 'BOT_ACTIVE'|'HUMAN_PENDING'|'HUMAN_ACTIVE'|'CLOSED';
export interface SimulatorMessageInput {senderId:string;eventId:string;text:string}
export interface SimulatorMessageResult {accepted:boolean;duplicate:boolean;conversationId:string;conversationVersion:number;messageId:string|null;deliveryStatus:string;workflowState:string;ownershipState:OwnershipState;intent:string;reply:string|null;validatorDecision:string;catalogSource:string|null}
export interface DashboardAPI {
 listLeads(filters:Record<string,string>):Promise<BackendResult<Lead[]>>;
 updateLead(id:number,changes:Partial<Lead>):Promise<BackendResult<Lead>>;
 claimConversation(id:number,expectedVersion:number):Promise<BackendResult<{owner:'human';version:number}>>;
 releaseConversation(id:number,expectedVersion:number):Promise<BackendResult<{owner:'assistant';version:number}>>;
 sendMessage(id:number,text:string,idempotencyKey:string):Promise<BackendResult<{accepted:boolean;messageId:string}>>;
 uploadDocument(file:File,projectId:number):Promise<BackendResult<{documentId:string;status:'processing'}>>;
 publishDocument(documentId:string,version:number,confirmedFields:Record<string,string>):Promise<BackendResult<{status:'published'}>>;
 requestVisit(leadId:number,projectId:number,date:string,repId:string):Promise<BackendResult<{status:'pending_confirmation'}>>;
}
