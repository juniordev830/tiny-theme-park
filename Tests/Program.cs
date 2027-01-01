using TinyThemePark;

var checks = 0;
void Check(bool condition, string message)
{
    checks++;
    if (!condition) throw new Exception("Failed: " + message);
}
var park = new ParkEconomy();
Check(park.Coins == 300, "initial money");
Check(park.Attractions == 1, "starter attraction");
Check(park.BuildCost == 130, "first expansion cost");
Check(park.TryBuildRide(), "ride should be affordable");
Check(park.Attractions == 2, "second ride created");
Check(park.Coins == 170, "balance reduced");
Check(park.BuildCost == 160, "cost rises with attractions");
Check(park.TryBuildRide(), "third ride affordable");
Check(!park.TryBuildRide(), "cannot build with insufficient balance");
park.SimulateMinute();
Check(park.Visitors == 8, "visitor growth");
Check(park.MinutesElapsed == 1, "time progresses");
Check(park.Happiness >= 30 && park.Happiness <= 100, "bounded happiness");
try
{
    _ = new ParkEconomy(-1,1);
    throw new Exception("Negative initial funds were accepted.");
}
catch (ArgumentOutOfRangeException) { }
var baseline = new ParkEconomy(300, 2);
var promoted = new ParkEconomy(300, 2);
Check(promoted.MarketingCost == 65, "marketing price scales with attractions");
Check(promoted.TryLaunchCampaign(), "campaign can be purchased");
Check(promoted.Coins == 235, "campaign charges coins once");
Check(promoted.CampaignMinutesRemaining == 5, "campaign lasts five simulated minutes");
Check(!promoted.TryLaunchCampaign(), "active campaign cannot be purchased twice");
for (var i = 0; i < 5; i++)
{
    baseline.SimulateMinute();
    promoted.SimulateMinute();
}
Check(promoted.CampaignMinutesRemaining == 0, "campaign expires on fifth minute");
Check(promoted.Visitors > baseline.Visitors, "advertising increases arrivals");
Check(promoted.Happiness > baseline.Happiness, "campaign improves satisfaction");
Check(promoted.TryLaunchCampaign(), "expired campaign can be purchased again");
var poor = new ParkEconomy(10, 1);
Check(!poor.TryLaunchCampaign(), "cannot spend more coins than available");
Check(poor.Coins == 10 && poor.CampaignMinutesRemaining == 0, "failed purchase does not change state");
var wealthy = new ParkEconomy(int.MaxValue, 1);
wealthy.SimulateMinute();
Check(wealthy.Coins == int.MaxValue, "income is capped rather than overflowing the balance");
Check(wealthy.LastMinuteNetRevenue == 2, "net revenue is visitors times price less upkeep");
var empty = new ParkEconomy(0, 0);
empty.SimulateMinute();
Check(empty.Coins == 0 && empty.LastMinuteNetRevenue == 0, "empty park has no operating revenue");
Check(park.LastMinuteNetRevenue == park.Visitors * 3 - park.Attractions * 4, "net revenue reflects costs");
var unopened = new ParkEconomy(300, 0);
Check(unopened.TryLaunchCampaign(), "marketing can be purchased before the first attraction");
var unopenedForecast = unopened.PreviewNextMinute();
Check(unopenedForecast.Visitors == 0 && unopenedForecast.NetRevenue == 0 && unopenedForecast.Balance == 255,
    "an active campaign does not attract or charge visitors before the park has a ride");
unopened.SimulateMinute();
Check(unopened.Visitors == 0 && unopened.Coins == 255 && unopened.CampaignMinutesRemaining == 4,
    "the campaign countdown runs without generating ticket revenue in an empty park");
Check(unopened.TryBuildRide(), "the first attraction can open during the campaign");
unopened.SimulateMinute();
Check(unopened.Visitors == 6 && unopened.LastMinuteNetRevenue == 14 && unopened.Coins == 169,
    "the remaining campaign boosts arrivals after the first attraction opens");
var forecastPark = new ParkEconomy(300, 2);
Check(forecastPark.TryLaunchCampaign(), "launch a campaign before forecasting");
var forecast = forecastPark.PreviewNextMinute();
Check(forecast.Visitors == 9 && forecast.NetRevenue == 19 && forecast.Balance == 254, "forecast accounts for marketing and upkeep");
Check(forecastPark.Visitors == 0 && forecastPark.Coins == 235 && forecastPark.CampaignMinutesRemaining == 5
    && forecastPark.MinutesElapsed == 0, "forecast does not advance simulation");
forecastPark.SimulateMinute();
Check(forecastPark.Visitors == forecast.Visitors && forecastPark.Coins == forecast.Balance
    && forecastPark.Happiness == forecast.Happiness && forecastPark.LastMinuteNetRevenue == forecast.NetRevenue,
    "forecast and simulation agree");
Console.WriteLine("Park economy checks passed, including revenue reporting and overflow protection.");

// Sequence behind B and M in the Unity panel, before the first timer tick.
var session = new ParkEconomy();
Check(session.TryBuildRide() && session.Attractions == 2 && session.Coins == 170, "B buys the second ride");
Check(session.TryLaunchCampaign() && session.Coins == 105, "M charges for the two-ride campaign");
// Reference balances from docs/VALIDACAO_UNITY.md, independent of the forecast.
int[] expectedBalances = {124, 170, 243, 343, 470};
for (var remaining = 5; remaining > 0; remaining--)
{
    var balance = session.Coins;
    Check(session.CampaignMinutesRemaining == remaining, "campaign countdown");
    Check(!session.TryLaunchCampaign(), "repeated marketing request rejected");
    Check(session.Coins == balance && session.CampaignMinutesRemaining == remaining,
        "repeated request neither charges nor restarts the countdown");
    var minute = 6 - remaining;
    var expected = expectedBalances[minute - 1];
    Check(session.PreviewNextMinute().Balance == expected, $"panel forecast at minute {minute}");
    session.SimulateMinute();
    Check(session.MinutesElapsed == minute && session.Coins == expected,
        $"elapsed time and actual balance at minute {minute}");
    Check(session.Attractions == 2 && session.CampaignMinutesRemaining == remaining - 1,
        $"ride count and remaining campaign time at minute {minute}");
}
Check(session.CampaignMinutesRemaining == 0 && session.Coins == 470, "fifth minute closes campaign");
var restarted = new ParkEconomy();
Check(restarted.Coins == 300 && restarted.Attractions == 1 && restarted.MinutesElapsed == 0 &&
    restarted.CampaignMinutesRemaining == 0, "fresh economy has no previous session state");
Console.WriteLine("Park session sequence passed.");


// Core stress case: the constructor accepts a larger layout than the visual
// prototype, but all economic limits and forecasts still hold.
var saturated = new ParkEconomy(int.MaxValue, 20);
Check(!saturated.TryBuildRide(), "expansion above construction limit is rejected");
for (var minute = 0; minute < 100; minute++)
    saturated.SimulateMinute();
var saturatedForecast = saturated.PreviewNextMinute();
Check(saturated.Visitors == 150 && saturated.Happiness == 100 &&
    saturated.Coins == int.MaxValue && saturated.MinutesElapsed == 100,
    "visitor, happiness and balance bounds survive long running core simulation");
Check(saturatedForecast.Visitors == 150 && saturatedForecast.Balance == int.MaxValue &&
    saturatedForecast.NetRevenue == 150 * 3 - 20 * 4,
    "saturated forecast respects limits and upkeep");
saturated.SimulateMinute();
Check(saturated.Visitors == saturatedForecast.Visitors &&
    saturated.Coins == saturatedForecast.Balance &&
    saturated.LastMinuteNetRevenue == saturatedForecast.NetRevenue &&
    saturated.MinutesElapsed == 101,
    "saturated forecast matches the next minute");
Console.WriteLine($"Park economy: {checks} checks passed.");

// A checkpoint retains every field that affects future simulation and reporting.
var checkpointPark = new ParkEconomy(500, 2);
Check(checkpointPark.TryLaunchCampaign(), "checkpoint fixture campaign");
checkpointPark.SimulateMinute();
Check(checkpointPark.TryBuildRide(), "checkpoint fixture expansion after last minute");
var checkpoint = checkpointPark.ExportSnapshot();
var restored = ParkEconomy.FromSnapshot(checkpoint);
Check(restored.ExportSnapshot() == checkpoint, "checkpoint round trip is canonical");
Check(!ReferenceEquals(restored, checkpointPark), "restored session is independent");
for (var minute = 0; minute < 9; minute++)
{
    var a = restored.PreviewNextMinute();
    var b = checkpointPark.PreviewNextMinute();
    Check(a.Visitors == b.Visitors && a.NetRevenue == b.NetRevenue &&
        a.Balance == b.Balance && a.Happiness == b.Happiness, "checkpoint predicts same next minute");
    restored.SimulateMinute();
    checkpointPark.SimulateMinute();
    Check(restored.ExportSnapshot() == checkpointPark.ExportSnapshot(), "checkpoint resumes deterministically");
}
var capturedBeforeMutation = restored.ExportSnapshot();
restored.SimulateMinute();
Check(checkpointPark.ExportSnapshot() == capturedBeforeMutation,
    "mutating restored checkpoint does not affect original");
var originalCulture = System.Globalization.CultureInfo.CurrentCulture;
try
{
    System.Globalization.CultureInfo.CurrentCulture = new System.Globalization.CultureInfo("ar-SA");
    Check(ParkEconomy.FromSnapshot(checkpoint).ExportSnapshot() == checkpoint,
        "checkpoint is culture independent");
}
finally { System.Globalization.CultureInfo.CurrentCulture = originalCulture; }
Check(ParkEconomy.FromSnapshot(saturated.ExportSnapshot()).ExportSnapshot() ==
    saturated.ExportSnapshot(), "checkpoint preserves saturated state");
Check(ParkEconomy.FromSnapshot(new ParkEconomy().ExportSnapshot()).ExportSnapshot() ==
    new ParkEconomy().ExportSnapshot(), "checkpoint preserves fresh state");

foreach (string? invalid in new string?[] {
    null, "", new string('1', 129), "2|300|1|0|70|0|0|0",
    "1|300|1|0|70|0|0", "1|300|1|0|70|0|0|0|0",
    "1|-1|1|0|70|0|0|0", "1|300|21|0|70|0|0|0",
    "1|300|1|151|70|1|0|0", "1|300|1|0|101|0|0|0",
    "1|300|1|0|70|-1|0|0", "1|300|1|0|70|0|0|6",
    "1|300|1|0|70|1|451|0", "1|300|1|0|70|0|1|0",
    "1|300|0|1|70|1|0|0", "1|0300|1|0|70|0|0|0",
    "1|+300|1|0|70|0|0|0", "1|2147483648|1|0|70|0|0|0", "1|300|1|0|70|0|0|0\n"
})
{
    try { _ = ParkEconomy.FromSnapshot(invalid!); throw new Exception("invalid checkpoint accepted"); }
    catch (ArgumentException) { Check(true, "invalid checkpoint rejected"); }
}
Console.WriteLine($"Park economy including checkpoints: {checks} checks passed.");
