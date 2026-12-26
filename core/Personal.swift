import AppKit
import EventKit

func gmail() -> String {
    let source = """
    with timeout of 12 seconds
      tell application "Mail"
        set total to 0
        set found to 0
        repeat with acct in accounts
          if enabled of acct then
            set hostname to server name of acct
            if hostname is in {"imap.gmail.com", "imap.googlemail.com"} then
              set total to total + (unread count of mailbox "INBOX" of acct)
              set found to found + 1
            end if
          end if
        end repeat
        if found is 0 then return "missing"
        return total as text
      end tell
    end timeout
    """
    var error: NSDictionary?
    guard let script = NSAppleScript(source: source), script.compileAndReturnError(&error) else {return "script-error"}
    if CommandLine.arguments.last == "check" {return "ok"}
    if let value = script.executeAndReturnError(&error).stringValue {return value}
    return (error?["NSAppleScriptErrorNumber"] as? Int) == -1743 ? "denied" : "mail-error"
}

func schedule(_ mode: String) async -> String {
    let store = EKEventStore()
    guard (try? await store.requestFullAccessToEvents()) == true else {return "denied"}
    let now = Date(), cal = Calendar.current
    let today = cal.startOfDay(for: now)
    let start = mode == "tomorrow" ? cal.date(byAdding:.day,value:1,to:today)! : now
    let end = cal.date(byAdding:.day,value:mode == "next" ? 30 : 1,to:cal.startOfDay(for:start))!
    let predicate = store.predicateForEvents(withStart:start,end:end,calendars:nil)
    let events = store.events(matching:predicate).filter {
        $0.status != .canceled && $0.endDate > start && $0.startDate < end &&
        (mode != "next" || (!$0.isAllDay && $0.startDate >= now)) &&
        !($0.attendees ?? []).contains { $0.isCurrentUser && $0.participantStatus == .declined }
    }.sorted { $0.startDate < $1.startDate }
    let fmt = DateFormatter()
    fmt.locale = Locale(identifier:"ru_RU")
    fmt.dateFormat = mode == "next" ? "d MMMM 'в' HH:mm" : "HH:mm"
    var lines = [String(events.count)]
    for event in events.prefix(mode == "next" ? 1 : 3) {
        let when = event.isAllDay ? "Весь день" : event.startDate < now ? "Сейчас" : fmt.string(from:event.startDate)
        let title = (event.title ?? "Событие").split(whereSeparator:{$0.isWhitespace}).joined(separator:" ")
        lines.append(when+" — "+String(title.prefix(64)))
    }
    return lines.joined(separator:"\n")
}

let mode = CommandLine.arguments.last ?? ""
switch mode {
case "gmail","check": print(gmail())
case "today","tomorrow","next": print(await schedule(mode))
default: print("invalid")
}
