---------------------------- MODULE StudyLifecycle ----------------------------
VARIABLES host, store, session, recordOpen, lastCause

vars == <<host, store, session, recordOpen, lastCause>>

HostStates == {"Stopped", "Running"}
StoreStates == {"Closed", "Unattached", "Unreadable", "Open"}
SessionStates == {"None", "Opening", "Front", "Revealed", "Editing", "Finished", "Failed"}
Recorded == SessionStates \ {"None", "Opening"}
Causes == {"left", "finished", "host-stopped", "recovered"}

TypeOK ==
    /\ host \in HostStates
    /\ store \in StoreStates
    /\ session \in SessionStates
    /\ recordOpen \in BOOLEAN
    /\ lastCause \in Causes \cup {"none"}

Init ==
    /\ host = "Stopped"
    /\ store = "Closed"
    /\ session = "None"
    /\ recordOpen = FALSE
    /\ lastCause = "none"

Recover ==
    IF recordOpen
    THEN recordOpen' = FALSE /\ lastCause' = "recovered"
    ELSE UNCHANGED <<recordOpen, lastCause>>

HostStart ==
    /\ host = "Stopped"
    /\ host' = "Running"
    /\ session' = session
    /\ \/ store' = "Open" /\ Recover
       \/ store' \in {"Unattached", "Unreadable"} /\ UNCHANGED <<recordOpen, lastCause>>

Attach ==
    /\ host = "Running"
    /\ store = "Unattached"
    /\ store' = "Open"
    /\ Recover
    /\ UNCHANGED <<host, session>>

Begin ==
    /\ store = "Open"
    /\ session = "None"
    /\ session' = "Opening"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Opened ==
    /\ session = "Opening"
    /\ session' \in {"Front", "Finished"}
    /\ recordOpen' = TRUE
    /\ UNCHANGED <<host, store, lastCause>>

OpenFailed ==
    /\ session = "Opening"
    /\ session' = "None"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Reveal ==
    /\ session = "Front"
    /\ session' = "Revealed"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Grade ==
    /\ session = "Revealed"
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Undo ==
    /\ session \in {"Front", "Revealed", "Finished"}
    /\ session' = "Front"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Edit ==
    /\ session \in {"Front", "Revealed"}
    /\ session' = "Editing"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

ReturnToStudy ==
    /\ session = "Editing"
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

NewPresentation ==
    /\ session \in {"Front", "Revealed"}
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

CardReturns ==
    /\ session = "Finished"
    /\ session' = "Front"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

ActionFailed ==
    /\ session \in {"Front", "Revealed", "Finished"}
    /\ session' = "Failed"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Retry ==
    /\ session = "Failed"
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Leave ==
    /\ session \in Recorded
    /\ lastCause' = IF session = "Finished" THEN "finished" ELSE "left"
    /\ session' = "None"
    /\ recordOpen' = FALSE
    /\ UNCHANGED <<host, store>>

HostStop ==
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ session' = "None"
    /\ IF session \in Recorded
       THEN recordOpen' = FALSE /\ lastCause' = "host-stopped"
       ELSE UNCHANGED <<recordOpen, lastCause>>

Crash ==
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ session' = "None"
    /\ UNCHANGED <<recordOpen, lastCause>>

SessionEnds == Leave \/ HostStop \/ Crash

Next ==
    \/ HostStart \/ Attach \/ Begin \/ Opened \/ OpenFailed \/ Reveal \/ Grade \/ Undo
    \/ Edit \/ ReturnToStudy \/ NewPresentation \/ CardReturns \/ ActionFailed \/ Retry
    \/ SessionEnds

Spec == Init /\ [][Next]_vars /\ WF_vars(SessionEnds)

SessionNeedsOpenStore == session # "None" => host = "Running" /\ store = "Open"

RecordAgrees == store = "Open" => (recordOpen <=> session \in Recorded)

EndHasCause ==
    [][recordOpen /\ ~recordOpen' =>
        lastCause' = CASE session = "Finished" /\ host' = "Running" -> "finished"
                       [] session \in Recorded /\ host' = "Running" -> "left"
                       [] session \in Recorded -> "host-stopped"
                       [] OTHER -> "recovered"]_vars

EverySessionEnds == session # "None" ~> session = "None"
=============================================================================
