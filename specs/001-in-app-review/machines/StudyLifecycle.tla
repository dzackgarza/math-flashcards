---------------------------- MODULE StudyLifecycle ----------------------------
VARIABLES host, store, session, recordOpen, lastCause, failure

vars == <<host, store, session, recordOpen, lastCause, failure>>

HostStates == {"Stopped", "Running"}
StoreStates == {"Closed", "Unattached", "Unreadable", "Open"}
SessionStates == {"None", "Opening", "Front", "Revealed", "Editing", "Finished"}
Recorded == SessionStates \ {"None", "Opening"}
Causes == {"left", "finished", "host-stopped", "recovered"}

TypeOK ==
    /\ host \in HostStates
    /\ store \in StoreStates
    /\ session \in SessionStates
    /\ recordOpen \in BOOLEAN
    /\ lastCause \in Causes \cup {"none"}
    /\ failure \in BOOLEAN

Init ==
    /\ host = "Stopped"
    /\ store = "Closed"
    /\ session = "None"
    /\ recordOpen = FALSE
    /\ lastCause = "none"
    /\ failure = FALSE

Recover ==
    IF recordOpen
    THEN recordOpen' = FALSE /\ lastCause' = "recovered"
    ELSE UNCHANGED <<recordOpen, lastCause>>

HostStart ==
    /\ failure' = FALSE
    /\ host = "Stopped"
    /\ host' = "Running"
    /\ session' = session
    /\ \/ store' = "Open" /\ Recover
       \/ store' \in {"Unattached", "Unreadable"} /\ UNCHANGED <<recordOpen, lastCause>>

Attach ==
    /\ failure' = FALSE
    /\ host = "Running"
    /\ store = "Unattached"
    /\ store' = "Open"
    /\ Recover
    /\ UNCHANGED <<host, session>>

Begin ==
    /\ failure' = FALSE
    /\ store = "Open"
    /\ session = "None"
    /\ session' = "Opening"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

OpenRefused ==
    /\ host = "Running"
    /\ store = "Unreadable"
    /\ session = "None"
    /\ UNCHANGED vars

Opened ==
    /\ failure' = FALSE
    /\ session = "Opening"
    /\ session' \in {"Front", "Finished"}
    /\ recordOpen' = TRUE
    /\ UNCHANGED <<host, store, lastCause>>

OpenFailed ==
    /\ failure' = FALSE
    /\ session = "Opening"
    /\ session' = "None"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Reveal ==
    /\ failure' = FALSE
    /\ session = "Front"
    /\ session' = "Revealed"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Grade ==
    /\ failure' = FALSE
    /\ session = "Revealed"
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Undo ==
    /\ failure' = FALSE
    /\ session \in {"Front", "Revealed", "Finished"}
    /\ session' = "Front"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Edit ==
    /\ failure' = FALSE
    /\ session \in {"Front", "Revealed"}
    /\ session' = "Editing"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

ReturnToStudy ==
    /\ failure' = FALSE
    /\ session = "Editing"
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

NewPresentation ==
    /\ failure' = FALSE
    /\ session \in {"Front", "Revealed"}
    /\ session' \in {"Front", "Finished"}
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

CardReturns ==
    /\ failure' = FALSE
    /\ session = "Finished"
    /\ session' = "Front"
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

ActionFailed ==
    /\ session \in Recorded
    /\ failure' = TRUE
    /\ UNCHANGED <<host, store, session, recordOpen, lastCause>>

Leave ==
    /\ failure' = FALSE
    /\ session \in Recorded
    /\ lastCause' = IF session = "Finished" THEN "finished" ELSE "left"
    /\ session' = "None"
    /\ recordOpen' = FALSE
    /\ UNCHANGED <<host, store>>

HostStop ==
    /\ failure' = FALSE
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ session' = "None"
    /\ IF session \in Recorded
       THEN recordOpen' = FALSE /\ lastCause' = "host-stopped"
       ELSE UNCHANGED <<recordOpen, lastCause>>

Crash ==
    /\ failure' = FALSE
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ session' = "None"
    /\ UNCHANGED <<recordOpen, lastCause>>

SessionEnds == Leave \/ HostStop \/ Crash

Next ==
    \/ HostStart \/ Attach \/ Begin \/ OpenRefused \/ Opened \/ OpenFailed \/ Reveal \/ Grade \/ Undo
    \/ Edit \/ ReturnToStudy \/ NewPresentation \/ CardReturns \/ ActionFailed
    \/ SessionEnds

Spec == Init /\ [][Next]_vars /\ WF_vars(SessionEnds)

FailureNeedsSession == failure => session \in Recorded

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
