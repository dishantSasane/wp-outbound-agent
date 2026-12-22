// Empty workspace state. Customer data is loaded only from authenticated APIs.
export const seed = {
  "company": "",
  "assistantActive": false,
  "assistantDraft": "",
  "assistantLive": "",
  "leads": [],
  "properties": [],
  "documents": [],
  "visits": [],
  "followups": [],
  "team": [],
  "media": [],
  "chats": {},
  "handled": {},
  "unreadNotifications": false,
  "settings": {
    "email": "",
    "hours": "",
    "retention": "30 days"
  },
  "review": {
    "checked": false,
    "published": false
  },
  "reports": {
    "enquiries": 0,
    "qualified": 0,
    "visits": 0,
    "completed": 0,
    "handoffs": 0,
    "response": "Unavailable",
    "trend": [],
    "previous": []
  }
};
export const statusOptions = ["New","Being Qualified","Qualified","Site Visit Requested","Site Visit Scheduled","Needs Follow-up","Closed"];
export const roles = ["Developer Administrator","Property Manager","Authorized Approver","Sales Manager","Sales Representative"];
