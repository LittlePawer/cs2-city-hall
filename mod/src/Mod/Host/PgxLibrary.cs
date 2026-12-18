// CS2 City Hall additions for AIRI Mayor. See NOTICE.
using System;
using System.Collections.Generic;
using System.Net.Http;
using System.Text;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using airimayor.Agent;

namespace airimayor.Host
{
    internal static class PgxLibrary
    {
        internal static readonly AgentToolDeclaration Search = new AgentToolDeclaration
        {
            Name = "search_city_guides",
            Description = "Read current figures, guide cards, past experiments, local encyclopedia, Wiki matches and document IDs. Use read_city_skills for full playbooks and references. Ask in Chinese or English.",
            ParametersJson = "{\"type\":\"object\",\"properties\":{\"query\":{\"type\":\"string\",\"maxLength\":300}},\"required\":[\"query\"],\"additionalProperties\":false}"
        };
        internal static readonly AgentToolDeclaration Read = new AgentToolDeclaration
        {
            Name = "read_city_skills",
            Description = "Read one or more playbooks, references or Wiki excerpts together. Pass distinct ids from search_city_guides. Follow each nextOffset with the same document id for more text. Follow localTools for available city actions.",
            ParametersJson = "{\"type\":\"object\",\"properties\":{\"ids\":{\"type\":\"array\",\"items\":{\"type\":\"string\"},\"minItems\":1,\"maxItems\":19,\"uniqueItems\":true},\"offset\":{\"type\":\"integer\",\"minimum\":0}},\"required\":[\"ids\"],\"additionalProperties\":false}"
        };
        internal static readonly AgentToolDeclaration Propose = new AgentToolDeclaration
        {
            Name = "propose_city_skill",
            Description = "Suggest one improvement to a playbook for later review, grounded in a measured sampleId from this city session. Include the observed change and a checkable recommendation. No changes to city or playbooks.",
            ParametersJson = "{\"type\":\"object\",\"properties\":{\"skill\":{\"type\":\"string\"},\"sampleId\":{\"type\":\"string\"},\"suggestion\":{\"type\":\"string\",\"minLength\":1,\"maxLength\":400}},\"required\":[\"skill\",\"sampleId\",\"suggestion\"],\"additionalProperties\":false}"
        };
        private static readonly HttpClient Client = new HttpClient(
            new HttpClientHandler { UseProxy = false, AllowAutoRedirect = false })
            { Timeout = TimeSpan.FromSeconds(2) };

        private static string run;
        internal static void StartRun() => run = Guid.NewGuid().ToString("N");

        // Capture on the simulation queue. Do not read Unity entities from the inference thread.
        private static async Task<JsonObject> Snapshot(CancellationToken token)
        {
            var bridge = CS2MCP.BridgeSystem.Instance;
            if (bridge == null) return null;
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(token);
            timeout.CancelAfter(3000);
            var city = bridge.InvokeAsync("/city/overview", cancellationToken: timeout.Token);
            var budget = bridge.InvokeAsync("/city/budget", cancellationToken: timeout.Token);
            var loan = bridge.InvokeAsync("/city/budget", new Dictionary<string,string> { ["kind"] = "loan" }, cancellationToken: timeout.Token);
            var services = bridge.InvokeAsync("/city/services", cancellationToken: timeout.Token);
            var reads = Task.WhenAll(city, budget, loan, services);
            if (await Task.WhenAny(reads, Task.Delay(3000, token)).ConfigureAwait(false) != reads) return null;
            var rows = await reads.ConfigureAwait(false);
            foreach (var row in rows) if (row == null || !row.Success) return null;
            var c = JsonNode.Parse(rows[0].Body);
            if ((string)c["cityName"] != AgentUISystem.Experiment) return null;
            var b = JsonNode.Parse(rows[1].Body);
            var l = JsonNode.Parse(rows[2].Body);
            var s = JsonNode.Parse(rows[3].Body);
            return new JsonObject {
                ["cash"] = c["money"]?.DeepClone(), ["population"] = c["population"]?.DeepClone(),
                ["paused"] = c["simulationPaused"]?.DeepClone(), ["balance"] = b["balance"]?.DeepClone(),
                ["income"] = b["totalIncome"]?.DeepClone(), ["tax"] = b["totalTaxIncome"]?.DeepClone(),
                ["upkeep"] = b["expenses"]?["ServiceUpkeep"]?.DeepClone(),
                ["interest"] = b["expenses"]?["LoanInterest"]?.DeepClone(),
                ["loan"] = l["currentLoan"]?["amount"]?.DeepClone(),
                ["powerNeed"] = s["electricity"]?["consumption"]?.DeepClone(),
                ["powerServed"] = s["electricity"]?["fulfilledConsumption"]?.DeepClone(),
                ["water"] = s["water"]?.DeepClone()
            };
        }

        private static async Task<string> Request(JsonObject payload, CancellationToken token)
        {
            payload["run"] = run;
            payload["city"] = AgentUISystem.Experiment;
            payload["id"] = Guid.NewGuid().ToString("N");
            using var content = new StringContent(payload.ToJsonString(), Encoding.UTF8, "application/json");
            using var request = new HttpRequestMessage(HttpMethod.Post, "http://127.0.0.1:18739/lookup") { Content = content };
            request.Headers.Add("X-Council", AgentUISystem.CouncilLease);
            using var reply = await Client.SendAsync(request, token).ConfigureAwait(false);
            reply.EnsureSuccessStatusCode();
            return await reply.Content.ReadAsStringAsync().ConfigureAwait(false);
        }

        internal static async Task<AgentToolResult> InvokeAsync(string name, string args, CancellationToken token)
        {
            try
            {
                var input = JsonNode.Parse(args).AsObject();
                if (name == Read.Name || name == Propose.Name)
                {
                    var reply = await Request(new JsonObject {
                        ["operation"] = name == Read.Name ? "read" : "propose", ["args"] = input
                    }, token).ConfigureAwait(false);
                    return new AgentToolResult { Success = JsonNode.Parse(reply)["error"] == null, Text = reply };
                }
                if (name != Search.Name) throw new ArgumentException();
                string query = (string)input["query"];
                if (string.IsNullOrWhiteSpace(query) || query.Length > 300) throw new ArgumentException();
                var entry = PgxGlossary.Find(query);
                var text = await Request(new JsonObject { ["query"] = query, ["snapshot"] = await Snapshot(token) }, token).ConfigureAwait(false);
                var response = JsonNode.Parse(text).AsObject();
                if (!string.IsNullOrWhiteSpace(entry)) response["gameEncyclopedia"] = entry;
                return new AgentToolResult { Success = true, Text = response.ToJsonString() };
            }
            catch (Exception) when (!token.IsCancellationRequested)
            {
                return new AgentToolResult { Success = false, Text = "Guide unavailable. Use live game tools." };
            }
        }

        internal static async Task<string> Observe(string name, string text, CancellationToken token)
        {
            if (name != "place_building" && name != "build_network" && name != "zone" &&
                name != "get_services" && name != "get_progression" && name != "set_budget" &&
                name != "get_budget" && name != "set_simulation") return text;
            try
            {
                if (string.IsNullOrEmpty(text) || !(JsonNode.Parse(text) is JsonObject result)) return text;
                var data = new JsonObject();
                bool sampled = name == "set_simulation" && result["completed"]?.GetValue<bool>() == true
                    && result["targetReached"]?.GetValue<bool>() == true;
                if (name == "set_simulation" && !sampled) return text;
                foreach (var key in new[] {"error","prefab","placed","cellsChanged","water","milestone",
                    "zone","cellsSkippedProtected","service","appliedPercent","requestedAmount","taxRates",
                    "balance","currentLoan","hours","built","area","appliedRate"})
                    if (result[key] != null) data[key] = result[key].DeepClone();
                bool hint = data["error"] != null || name == "get_services" || name == "get_progression"
                    || sampled || name == "get_budget" || name == "set_budget" || name == "place_building";
                var payload = new JsonObject {
                    ["tool"] = name, ["data"] = data, ["lookup"] = hint
                };
                if (sampled) payload["snapshot"] = await Snapshot(token).ConfigureAwait(false);
                var found = await Request(payload, token).ConfigureAwait(false);
                if (hint && (sampled || found.Length < 4096) && JsonNode.Parse(found) is JsonObject notes &&
                    (notes["cityNow"] != null || (notes["guide"] is JsonArray cards && cards.Count > 0)))
                {
                    result["referenceOnly"] = notes;
                    return result.ToJsonString();
                }
            }
            catch (Exception) when (!token.IsCancellationRequested) { /* Never retry a completed city action for a failed lookup. */ }
            return text;
        }
    }
}
