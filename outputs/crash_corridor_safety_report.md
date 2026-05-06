# High-Level Corridor Crash Analysis

Crash dataset: filtered to 39.66652 to 39.67475 lat, -75.75439 to -75.75240 lon, point-based Shapefile, 2019-2024.

## Executive Summary

The dataset contains 146 crash records over 2019-02-14 to 2024-12-02. Crashes are predominantly property-damage-only (117), with 29 injury crashes and 0 fatal crash. Because exposure data such as AADT and pedestrian/bicycle volumes were not provided, this report is a frequency-based network screening rather than a crash-rate or risk model.

## Maps

Interactive map: [maps/crash_interactive_map.html](maps/crash_interactive_map.html)

The map includes crash points colored by severity, crash type layers, weighted heatmap, hotspot grid, and separate pedestrian and bicycle layers.

## Network Screening

Hotspot 1: near 39.674, -75.753, with 58 crashes and 22.4% injury/fatal crashes. The dominant pattern is front to rear, with primary factor 'Driver inattention, distraction, or fatigue'. Hotspot 2: near 39.667, -75.753, with 28 crashes and 28.6% injury/fatal crashes. The dominant pattern is front to rear, with primary factor 'Driver inattention, distraction, or fatigue'. Hotspot 3: near 39.673, -75.753, with 15 crashes and 6.7% injury/fatal crashes. The dominant pattern is front to rear, with primary factor 'Driver inattention, distraction, or fatigue'.

**Key Hotspot Insight — Park Place:** The Park Place intersection stands out as the highest-crash location along the corridor. Field observations indicate that the intersection has a **very small turning radius**, which constrains vehicle paths during turning movements and contributes to angle and sideswipe conflicts. Additionally, the **short braking distance** on approach limits drivers' ability to react to queued or slowing traffic, directly contributing to the high frequency of rear-end crashes at this location. These geometric deficiencies compound the effects of driver inattention and following-too-close behavior identified in the crash data.

## Crash Pattern Diagnosis

The top three crash types along this corridor are **Rear-end** (81, 55.5%), **Angle** (25, 17.1%), and **Hit Fixed Object (HFO)** (12, 8.2%). The dominance of rear-end crashes is consistent with queuing and short braking distances at key intersections, while the prevalence of angle crashes suggests turning-movement conflicts at locations with constrained geometry. HFO crashes may reflect lane departure or loss-of-control events tied to tight curvature. The peak hours are 15:00 (14), 18:00 (14), 16:00 (14), 17:00 (12), 08:00 (10), which points to recurring conflicts during afternoon traffic demand and queue formation. Most crashes occurred under routine conditions: roadway surface was commonly dry and lighting was commonly daylight, while the leading weather condition was clear.

As shown in Figure 1, front-to-rear (rear-end) crashes dominate the corridor with 81 occurrences — more than three times the next most frequent type. Angle crashes (25) rank second, followed by "Not a collision between two vehicles" (12), which includes HFO and single-vehicle events. This distribution underscores a corridor characterized by queuing-related conflicts and turning-movement issues at intersections.

![Figure 1. Crash type distribution](charts/crash_type_distribution.png)

## Severity and Temporal Patterns

As illustrated in Figure 2, the vast majority of crashes (117, 80.1%) resulted in property damage only, while 29 crashes (19.9%) involved personal injuries. No fatal crashes were recorded during the study period. Although the overall severity profile is relatively low, certain subgroups — particularly pedestrian and bicycle crashes — exhibit substantially higher injury rates (66.7% and 50.0%, respectively), as discussed in the Pedestrian and Bicycle Safety section.

![Figure 2. Severity distribution](charts/severity_distribution.png)

Figure 3 reveals a clear afternoon peak in crash frequency, with the highest counts occurring between 3:00 PM and 6:00 PM (14 crashes each at hours 15, 16, and 18). A secondary morning peak appears at 8:00 AM (10 crashes). This pattern aligns with PM peak-hour congestion and queue formation — conditions that are especially conducive to rear-end crashes at locations with short braking distances such as Park Place.

![Figure 3. Time-of-day distribution](charts/time_of_day_distribution.png)

Figure 4 shows the annual crash trend from 2019 to 2024. Total crashes dipped in 2020 (14 crashes), likely reflecting reduced traffic volumes during the COVID-19 pandemic. Following recovery, crashes climbed steadily from 18 in 2021 to 29 in 2022, and reached the highest level of 32 in 2024. The injury/fatal crash count has remained relatively stable (ranging from 2 to 7 per year), suggesting that the increase in total crashes has been driven primarily by property-damage-only incidents. The upward trend in recent years reinforces the need for proactive safety interventions along this corridor.

![Figure 4. Annual crash trend](charts/annual_crash_trend.png)

## Pedestrian and Bicycle Safety

Pedestrian crashes total 3, with 2 injury/fatal outcomes (66.7%). Bicycle crashes total 2, with 1 injury/fatal outcomes (50.0%). These vulnerable-road-user crashes are a small share of total crashes, but their severity profile is much higher than the corridor average of 19.9%.

Notably, **all 3 pedestrian crashes are concentrated at the Park Place intersection**, and **both bicycle crashes occurred at Inspiration Blvd**. This spatial clustering indicates that vulnerable-road-user conflicts are not distributed along the corridor but are instead tied to specific intersection environments — likely driven by crossing exposure, turning-movement conflicts, and the geometric constraints at those locations.

## Contributing Factors

The pattern is consistent with a corridor where operational conflicts are concentrated at intersection or access-point areas. Rear-end crashes typically indicate queuing, abrupt stops, short reaction time, following-too-close behavior, or signal progression issues. Angle crashes suggest turning and crossing conflicts, decision complexity, possible sight-distance limits, or traffic-control compliance issues. HFO crashes point to potential lane departure or loss-of-control scenarios, possibly exacerbated by tight curb radii and narrow lane geometry at constrained intersections.

The elevated severity of pedestrian and bicycle crashes points to exposure at crossings or driveway conflict points, visibility limitations, speed choice, and limited physical separation from motor vehicles. The concentration of all pedestrian crashes at Park Place and all bicycle crashes at Inspiration Blvd suggests that targeted, location-specific interventions at these two intersections would address the majority of vulnerable-road-user safety concerns along the corridor.

At **Park Place** in particular, the combination of a very small turning radius and short braking distance creates a compounding effect: tight geometry forces vehicles into slower, wider turning movements that expose pedestrians to longer conflict windows, while the limited stopping sight distance on approach increases the likelihood of rear-end crashes for vehicles responding to queues or turning traffic.

## Countermeasure Insight

High-level countermeasure candidates include:

**Park Place (highest crash frequency; all pedestrian crashes):**
- Geometric review of the turning radius — consider curb radius reconstruction or truck-apron design to improve turning paths while maintaining pedestrian crossing distance
- Advance warning signage and enhanced pavement markings to address the short braking distance on approach
- High-visibility crosswalks with pedestrian leading intervals
- Protected turn phasing to reduce angle and pedestrian conflicts during turning movements

**Inspiration Blvd (all bicycle crashes):**
- Protected or separated bicycle facilities through the intersection
- Bicycle-specific signal phases or leading intervals
- Improved sight-distance and visibility treatments at bicycle conflict points

**Corridor-wide:**
- Signal timing and progression adjustments to reduce rear-end queuing conflicts
- Improved lighting and retroreflective signing
- Access-management review and lane-use clarification
- Speed-management treatments near vulnerable-road-user conflict zones

## Tables

### Table 1. Crash Type Distribution

| Crash Type | Count | Percent |
| --- | --- | --- |
| Front to rear | 81 | 55.5% |
| Angle | 25 | 17.1% |
| Sideswipe, same direction | 17 | 11.6% |
| Not a collision between two vehicles | 12 | 8.2% |
| Front to front | 8 | 5.5% |
| Unknown | 2 | 1.4% |
| Sideswipe, opposite direction | 1 | 0.7% |

### Table 2. Severity Distribution

| Severity | Count | Percent |
| --- | --- | --- |
| Property Damage Only | 117 | 80.1% |
| Personal Injury Crash | 29 | 19.9% |

### Table 3. Pedestrian and Bicycle Crash Counts

| Category | Count | Percent |
| --- | --- | --- |
| Pedestrian involved | 3 | 2.1% |
| Bicycle involved | 2 | 1.4% |
| Pedestrian or bicycle involved | 5 | 3.4% |
| Both pedestrian and bicycle flagged | 0 | 0.0% |

### Table 3B. Pedestrian or Bicycle Crash Type Distribution

| Crash Type | Count | Percent |
| --- | --- | --- |
| Not a collision between two vehicles | 5 | 100.0% |

### Table 4. Top Crash Hotspot Cells

| Rank | Center Latitude | Center Longitude | Count | Injury/Fatal Count | Injury/Fatal Rate | Pedestrian Count | Bicycle Count | Dominant Crash Type | Dominant Primary Factor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 39.674 | -75.753 | 58 | 13 | 22.4% | 2 | 0 | Front to rear | Driver inattention, distraction, or fatigue |
| 2 | 39.667 | -75.753 | 28 | 8 | 28.6% | 0 | 2 | Front to rear | Driver inattention, distraction, or fatigue |
| 3 | 39.673 | -75.753 | 15 | 1 | 6.7% | 0 | 0 | Front to rear | Driver inattention, distraction, or fatigue |
| 4 | 39.672 | -75.753 | 14 | 2 | 14.3% | 0 | 0 | Front to rear | Following too close |
| 5 | 39.674 | -75.754 | 13 | 4 | 30.8% | 1 | 0 | Front to rear | Driver inattention, distraction, or fatigue |
| 6 | 39.675 | -75.753 | 5 | 1 | 20.0% | 0 | 0 | Sideswipe, same direction | Improper passing |
| 7 | 39.668 | -75.753 | 4 | 0 | 0.0% | 0 | 0 | Front to rear | Driver inattention, distraction, or fatigue |
| 8 | 39.67 | -75.753 | 3 | 0 | 0.0% | 0 | 0 | Front to rear | Following too close |
| 9 | 39.671 | -75.753 | 3 | 0 | 0.0% | 0 | 0 | Front to rear | Following too close |
| 10 | 39.672 | -75.754 | 1 | 0 | 0.0% | 0 | 0 | Sideswipe, same direction | Improper backing |
| 11 | 39.669 | -75.753 | 1 | 0 | 0.0% | 0 | 0 | Front to rear | Following too close |
| 12 | 39.674 | -75.752 | 1 | 0 | 0.0% | 0 | 0 | Angle | Improper backing |
