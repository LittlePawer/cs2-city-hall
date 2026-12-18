// CS2 City Hall additions for AIRI Mayor. See NOTICE.
using System;
using System.Reflection;
using Colossal.UI.Binding;
using Game.City;
using Game.Common;
using Game.Prefabs;
using Game.Simulation;
using Game.Tutorials;
using Game.UI.InGame;
using Unity.Collections;
using Unity.Entities;

namespace airimayor.Host
{
    public sealed partial class AgentUISystem
    {
        private DateTime m_IntroCheck;
        private bool m_SkippedIntro;
        private bool m_StartedClock;
        private static readonly FieldInfo Award = typeof(MilestoneUISystem).GetField(
            "m_UnlockedMilestoneBinding", BindingFlags.NonPublic | BindingFlags.Instance);
        private static readonly MethodInfo AcknowledgeAward = typeof(MilestoneUISystem).GetMethod(
            "ClearUnlockedMilestone", BindingFlags.NonPublic | BindingFlags.Instance);

        private void CheckPgxAward()
        {
            if (!m_StartedClock)
            {
                m_StartedClock = true;
                var initial = World.GetOrCreateSystemManaged<SimulationSystem>();
                // Only at handover. Timed samples restore this pause, and the player can take over.
                initial.selectedSpeed = 0f;
                Journal("CLOCK paused for planning; the mayor can request short samples");
            }
            var ui = World.GetExistingSystemManaged<MilestoneUISystem>();
            if (ui == null || Award == null || AcknowledgeAward == null) return;
            if (Award.GetValue(ui) is ValueBinding<Entity> binding && binding.value != Entity.Null)
            {
                // Only the already-earned milestone notification has this close handler.
                AcknowledgeAward.Invoke(ui, null);
                Journal("AWARD acknowledged milestone popup");
            }
        }

        // Called on the UI thread only while the experiment has a valid lease.
        partial void CheckPgxIntro()
        {
            try
            {
                CheckPgxAward();
                if (DateTime.UtcNow < m_IntroCheck) return;
                m_IntroCheck = DateTime.UtcNow.AddSeconds(10);
                var tutorials = World.GetOrCreateSystemManaged<TutorialSystem>();
                bool intro = tutorials.tutorialIntroUnfinished;
                var city = World.GetOrCreateSystemManaged<CitySystem>();
                using var levels = EntityManager.CreateEntityQuery(ComponentType.ReadOnly<MilestoneLevel>());
                if (levels.CalculateEntityCount() != 1) return;
                int reached = levels.GetSingleton<MilestoneLevel>().m_AchievedMilestone;
                using var thresholds = EntityManager.CreateEntityQuery(ComponentType.ReadOnly<MilestoneData>());
                using var data = thresholds.ToComponentDataArray<MilestoneData>(Allocator.Temp);
                foreach (var m in data)
                {
                    if (m.m_Index != 1 || m.m_XpRequried <= 0) continue;
                    Journal("PROGRESS milestone=" + reached + " xp=" + city.XP + " firstThreshold=" + m.m_XpRequried + " intro=" + intro);
                    // A reload can grant a milestone while the tutorial still locks utilities.
                    if (intro && !m_SkippedIntro && city.XP >= m.m_XpRequried)
                    {
                        tutorials.SkipActiveList();
                        m_SkippedIntro = true;
                        Journal("INTRO skipped active introductory tutorial via game API");
                    }
                    else if (!intro)
                    {
                        m_IntroCheck = DateTime.UtcNow.AddMinutes(5);
                        m_SkippedIntro = false;
                    }
                    if (city.XP >= m.m_XpRequried) JournalOutlet();
                    break;
                }
            }
            catch (Exception e)
            {
                m_IntroCheck = DateTime.UtcNow.AddMinutes(3);
                Journal("INTRO check unavailable " + e.GetType().Name);
            }
        }

        private void JournalOutlet()
        {
            var prefabs = World.GetOrCreateSystemManaged<PrefabSystem>();
            using var q = EntityManager.CreateEntityQuery(ComponentType.ReadOnly<PrefabData>(),
                ComponentType.ReadOnly<UnlockRequirement>());
            using var entities = q.ToEntityArray(Allocator.Temp);
            foreach (var e in entities)
            {
                if (!prefabs.TryGetPrefab<PrefabBase>(e, out var prefab) || prefab.name != "SewageOutlet01") continue;
                bool LockedNow(Entity id) => EntityManager.HasComponent<Locked>(id) && EntityManager.IsComponentEnabled<Locked>(id);
                string report = "OUTLET locked=" + LockedNow(e);
                foreach (var r in EntityManager.GetBuffer<UnlockRequirement>(e, isReadOnly: true))
                    if (r.m_Prefab != Entity.Null && prefabs.TryGetPrefab<PrefabBase>(r.m_Prefab, out var requirement))
                        report += " " + requirement.name + " locked=" + LockedNow(r.m_Prefab);
                Journal(report);
                return;
            }
        }
    }
}
