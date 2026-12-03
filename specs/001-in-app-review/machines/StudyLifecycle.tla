---------------------------- MODULE StudyLifecycle ----------------------------
VARIABLES host, store, screen, recordOpen, lastCause, failure

vars == <<host, store, screen, recordOpen, lastCause, failure>>

HostStates == {"Stopped", "Running"}
StoreStates == {"Closed", "Unattached", "Unreadable", "Open"}
Screens == {"None", "Opening", "Front", "Revealed", "Editing", "Finished", "Lost"}
Active == {"Front", "Revealed", "Editing"}
Shown == Active \cup {"Finished"}
InSession == Active \cup {"Opening"}
Causes == {"left", "finished", "host-stopped", "recovered"}

TypeOK ==
    /\ host \in HostStates
    /\ store \in StoreStates
    /\ screen \in Screens
    /\ recordOpen \in BOOLEAN
    /\ lastCause \in Causes \cup {"none"}
    /\ failure \in BOOLEAN

Init ==
    /\ host = "Stopped"
    /\ store = "Closed"
    /\ screen = "None"
    /\ recordOpen = FALSE
    /\ lastCause = "none"
    /\ failure = FALSE

Recover ==
    IF recordOpen
    THEN recordOpen' = FALSE /\ lastCause' = "recovered"
    ELSE UNCHANGED <<recordOpen, lastCause>>

HostStart ==
    /\ host = "Stopped"
    /\ host' = "Running"
    /\ UNCHANGED <<screen, failure>>
    /\ \/ store' = "Open" /\ Recover
       \/ store' \in {"Unattached", "Unreadable"} /\ UNCHANGED <<recordOpen, lastCause>>

Attach ==
    /\ host = "Running"
    /\ store = "Unattached"
    /\ store' = "Open"
    /\ Recover
    /\ UNCHANGED <<host, screen, failure>>

Begin ==
    /\ host = "Running"
    /\ store \in {"Open", "Unreadable"}
    /\ screen = "None"
    /\ screen' = "Opening"
    /\ UNCHANGED <<host, store, recordOpen, lastCause, failure>>

SessionStarted ==
    /\ screen = "Opening"
    /\ store = "Open"
    /\ ~recordOpen
    /\ recordOpen' = TRUE
    /\ UNCHANGED <<host, store, screen, lastCause, failure>>

NextCard ==
    \/ screen' = "Front" /\ UNCHANGED <<recordOpen, lastCause>>
    \/ screen' = "Finished" /\ recordOpen' = FALSE /\ lastCause' = "finished"

Opened ==
    /\ screen = "Opening"
    /\ store = "Open"
    /\ recordOpen
    /\ NextCard
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store>>

OpenFailed ==
    /\ screen = "Opening"
    /\ store = "Unreadable" \/ ~recordOpen
    /\ screen' = "None"
    /\ UNCHANGED <<host, store, recordOpen, lastCause, failure>>

Reveal ==
    /\ screen = "Front"
    /\ screen' = "Revealed"
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Grade ==
    /\ screen = "Revealed"
    /\ NextCard
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store>>

UndoInSession ==
    /\ screen \in {"Front", "Revealed"}
    /\ screen' = "Front"
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

Edit ==
    /\ screen \in {"Front", "Revealed"}
    /\ screen' = "Editing"
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

ReturnToStudy ==
    /\ screen = "Editing"
    /\ NextCard
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store>>

NewPresentation ==
    /\ screen \in {"Front", "Revealed"}
    /\ NextCard
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store>>

NewSessionFromFinished ==
    /\ screen = "Finished"
    /\ screen' = "Front"
    /\ recordOpen' = TRUE
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store, lastCause>>

ActionFailed ==
    /\ screen \in Shown
    /\ failure' = TRUE
    /\ UNCHANGED <<host, store, screen, recordOpen, lastCause>>

Leave ==
    /\ screen \in Active
    /\ screen' = "None"
    /\ recordOpen' = FALSE
    /\ lastCause' = "left"
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store>>

LeaveEnded ==
    /\ screen \in {"Finished", "Lost"}
    /\ screen' = "None"
    /\ failure' = FALSE
    /\ UNCHANGED <<host, store, recordOpen, lastCause>>

HostStop ==
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ screen' = "None"
    /\ failure' = FALSE
    /\ IF screen \in InSession /\ recordOpen
       THEN recordOpen' = FALSE /\ lastCause' = "host-stopped"
       ELSE UNCHANGED <<recordOpen, lastCause>>

Crash ==
    /\ host = "Running"
    /\ host' = "Stopped"
    /\ store' = "Closed"
    /\ screen' = IF screen \in Shown \cup {"Lost"} THEN "Lost" ELSE "None"
    /\ failure' = FALSE
    /\ UNCHANGED <<recordOpen, lastCause>>

ScreenEnds == Leave \/ LeaveEnded \/ HostStop \/ Crash

Next ==
    \/ HostStart \/ Attach \/ Begin \/ SessionStarted \/ Opened \/ OpenFailed
    \/ Reveal \/ Grade \/ UndoInSession \/ Edit \/ ReturnToStudy \/ NewPresentation
    \/ NewSessionFromFinished \/ ActionFailed \/ ScreenEnds

Spec == Init /\ [][Next]_vars /\ WF_vars(ScreenEnds) /\ WF_vars(LeaveEnded)

ScreenNeedsOpenStore ==
    /\ screen \in Shown => host = "Running" /\ store = "Open"
    /\ screen = "Opening" => host = "Running"

RecordAgrees ==
    store = "Open" =>
        /\ screen \in Active => recordOpen
        /\ recordOpen => screen \in InSession

FailureNeedsScreen == failure => screen \in Shown

EndHasCause ==
    [][recordOpen /\ ~recordOpen' =>
        lastCause' = CASE screen' = "Finished" -> "finished"
                       [] screen \in InSession /\ host = "Running" /\ host' = "Running" -> "left"
                       [] screen \in InSession /\ host = "Running" -> "host-stopped"
                       [] OTHER -> "recovered"]_vars

EveryScreenEnds == screen # "None" ~> screen = "None"
=============================================================================
