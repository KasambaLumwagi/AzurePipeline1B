# Creating Your Power BI Visualizations

You have the data loaded! Here is how to build the two main dashboards.

## 1. User Distribution Map
**Goal:** Visualize where your 1 Billion users are located.

1.  **Select Visual:** In the **Visualizations** pane (right side), click the **Map** icon (looks like a globe).
2.  **Configure Fields:**
    *   Expand `gold_user_stats_by_location` in the Data pane.
    *   Drag **Cities** and **State** fields into the **Location** box in the Visualizations pane.
    *   Drag **user_count** into the **Bubble size** box.
3.  **Result:** You should see bubbles over US cities. Larger bubbles = more users.
    *   *Tip: Hover over a bubble to see the exact count.*

## 2. Credit Score & Age Analysis
**Goal:** See how credit scores are distributed across age groups.

1.  **Select Visual:** Click on a blank space in the canvas, then click the **Clustered Column Chart** icon (vertical bars).
2.  **Configure Fields:**
    *   Expand `gold_credit_score_analysis`.
    *   Drag **age_group** to the **X-axis** box.
    *   Drag **total_users** to the **Y-axis** box.
    *   Drag **credit_band** to the **Legend** box.
3.  **Result:** You will see groups of bars for each Age Group (18-24, 25-34...), broken down by Credit Band (Excellent, Good, etc.).

## 3. Adding Interactivity (Slicers)
1.  Click a blank space.
2.  Click the **Slicer** icon (looks like a funnel or checklist).
3.  Drag **State** from `gold_user_stats_by_location` into the **Field** box.
4.  **Try it:** Click on "CA" or "NY" in the slicer. Watch your Map and Bar Chart update instantly to show data only for that state!
