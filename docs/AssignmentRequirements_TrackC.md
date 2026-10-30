- Track C: Live Order Tracking
Customers can follow an order from placement to delivery.

• Model the status flow PLACED, PREPARING, READY, PICKED_UP, DELIVERED, plus CANCELLED (allowed only before PREPARING). Invalid transitions return an error and change nothing.

• Store a status history with timestamps and expose it at GET /orders/{id}/tracking.

• Return an estimated arrival time computed from the restaurant’s prep time and a simple
distance model, recomputed when the status changes.

• Provide live updates by polling or by server-sent events, and a small script that simulates a driver advancing an order.