// CS2 City Hall additions for AIRI Mayor. See NOTICE.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text.RegularExpressions;

namespace airimayor.Host
{
    internal static class PgxGlossary
    {
        private static readonly Lazy<Dictionary<string, (string Title, string Text)>> Entries =
            new Lazy<Dictionary<string, (string, string)>>(Load);

        // Prefer specific questions over generic matches such as "power" or "budget".
        private static readonly (string Section, string Pattern)[] Topics = {
            ("Loans", @"贷款|利息|借款|债务|还贷|\b(loans?|interest|debt|borrow)\b"),
            ("ServiceEconomy", @"服务预算|维护费|维护成本|服务费|削减开支|service budget|upkeep|maintenance cost"),
            ("Taxation", @"税率|税收|税负|加税|降税|\btax(es|ation)?\b"),
            ("Budget", @"赤字|亏损|破产|财政|预算|收支|结余|现金流|资金不足|盈利|\b(budget|deficit|balance|cash|finances?|bankrupt\w*|profit)\b"),
            ("ConnectingOutsidePower", @"外部电|外接电|接入外电|outside power|external power"),
            ("ImportingElectricity", @"进口电|买电|购电|import (electricity|power)"),
            ("WindPower", @"风电|风力|风机|wind (power|turbine)"),
            ("CoalPower", @"煤电|燃煤|火电|coal"),
            ("TransformerStation", @"变电|变压|transformer"),
            ("ElectricityBottleneck", @"电力瓶颈|电缆过载|power bottleneck"),
            ("ElectricityNetwork", @"停电|断电|电网|电缆|高压|低压|power line|power grid|voltage|blackout"),
            ("ElectricitySources", @"供电|发电|电力|缺电|水电|electricity|\bpower\b"),
            ("SewageOutlet", @"排污口|排水口|sewage outlet"),
            ("Sewage", @"污水|排污|sewer|sewage|wastewater"),
            ("WaterSources", @"供水|水源|缺水|\bwater\b"),
            ("WorkplaceAvailability", @"就业|工作岗位|失业|\b(jobs?|employment|unemployment)\b"),
            ("ZoneDemand", @"需求|demand"),
            ("ResidentialZones", @"住宅|住房|residential|housing"),
            ("Roads", @"开局|起步|修路|opening|new city|\broads?\b")
        };

        internal static string Find(string query)
        {
            if (string.IsNullOrWhiteSpace(query)) return null;
            var entries = Entries.Value;
            if (entries.TryGetValue(query.Trim(), out var exact)) return exact.Text;
            foreach (var topic in Topics)
                if (entries.TryGetValue(topic.Section, out var entry) &&
                    Regex.IsMatch(query, topic.Pattern, RegexOptions.IgnoreCase | RegexOptions.CultureInvariant))
                    return entry.Text;

            string closest = null;
            int length = 0;
            foreach (var item in entries.Values)
            {
                if (item.Title.Length <= length || !query.Contains(item.Title)) continue;
                closest = item.Text;
                length = item.Title.Length;
            }
            return closest;
        }

        private static Dictionary<string, (string, string)> Load()
        {
            var entries = new Dictionary<string, (string, string)>(StringComparer.OrdinalIgnoreCase);
            try
            {
                var managed = Path.GetDirectoryName(typeof(Game.Simulation.CitySystem).Assembly.Location);
                if (string.IsNullOrEmpty(managed)) return entries;
                var path = Path.Combine(managed, "..", "Content", "Game", "Locale.cok");
                using var file = File.OpenRead(path);
                using var zip = new ZipArchive(file, ZipArchiveMode.Read);
                var locale = zip.GetEntry("zh-HANS.loc");
                if (locale == null) return entries;
                using var reader = new BinaryReader(locale.Open());
                if (reader.ReadUInt16() != 1) return entries;
                reader.ReadString(); // English language name
                if (reader.ReadString() != "zh-HANS") return entries;
                reader.ReadString(); // Native language name
                int count = reader.ReadInt32();
                var titles = new Dictionary<string, string>();
                var bodies = new Dictionary<string, string>();
                for (int i = 0; i < count; i++)
                {
                    string key = reader.ReadString();
                    string value = reader.ReadString();
                    if (!key.StartsWith("Glossary.SECTION_", StringComparison.Ordinal)) continue;
                    var match = Regex.Match(key, @"^Glossary\.SECTION_(TITLE|CONTENT)\[([^\]]+)\]$");
                    if (!match.Success) continue;
                    var table = match.Groups[1].Value == "TITLE" ? titles : bodies;
                    value = Regex.Replace(value.Replace("**", ""), @"<[^>]*>", "");
                    table[match.Groups[2].Value] = Regex.Replace(value, @"\s+", " ").Trim();
                }
                foreach (var pair in titles)
                {
                    if (pair.Value.Length == 0 || !bodies.TryGetValue(pair.Key, out var body) || body.Length == 0) continue;
                    string entry = "【" + pair.Value + "】" + body;
                    if (entry.Length > 260)
                    {
                        int end = entry.LastIndexOf('。', 259);
                        entry = end < 0 ? entry.Substring(0, 259) + "…" : entry.Substring(0, end + 1);
                    }
                    entries.Add(pair.Key, (pair.Value, entry));
                }
            }
            catch (Exception ex) when (ex is IOException || ex is InvalidDataException ||
                ex is UnauthorizedAccessException || ex is FormatException)
            {
                // The local encyclopedia is optional. Keep the guide service available.
                entries.Clear();
            }
            return entries;
        }
    }
}
