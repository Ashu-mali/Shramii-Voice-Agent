// In mongosh: use shramii
db.call_logs.findOne({}, { _id: 0 })
db.call_logs.find({ "decision.human_required": true },
  { _id: 0, run_id: 1, visit_id: 1, "decision.reason": 1, transcript: 1 })
  .sort({ created_at: -1 })
