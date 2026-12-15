<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    String pageTitle = "Reschedule appointment";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonObject appointment = (JsonObject) request.getAttribute("appointment");
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    Map<String, List<JsonObject>> slotsByDate = (Map<String, List<JsonObject>>) request.getAttribute("slotsByDate");
    if (appointment == null || doctor == null) {
        response.sendRedirect(contextPath + "/my-appointments");
        return;
    }
    String appointmentId = appointment.get("appointment_id").getAsString();
    JsonObject currentSlot = appointment.has("slot") && !appointment.get("slot").isJsonNull()
            ? appointment.getAsJsonObject("slot") : null;
%>
<p><a class="muted" href="<%= contextPath %>/my-appointments">&larr; My appointments</a></p>
<h1>Reschedule appointment #<%= Html.escape(appointmentId) %></h1>

<div class="card">
    <table>
        <tbody>
        <tr>
            <th>Doctor</th>
            <td><%= Html.escape(doctor.get("name").getAsString()) %>
                <span class="muted">room <%= Html.escape(doctor.get("room").getAsString()) %></span></td>
        </tr>
        <tr>
            <th>Current slot</th>
            <td>
                <% if (currentSlot != null) { %>
                    <%= Html.escape(currentSlot.get("slot_date").getAsString()) %>
                    at <%= Html.escape(currentSlot.get("start_time").getAsString()) %>
                <% } else { %>
                    <span class="muted">&mdash;</span>
                <% } %>
            </td>
        </tr>
        </tbody>
    </table>
    <p class="muted" style="margin-bottom:0">
        A reschedule keeps the same doctor, so the price stays the same. The old slot is
        freed as soon as the new one is taken.
    </p>
</div>

<div class="card">
    <h2 style="margin-top:0">Free slots</h2>
    <% if (slotsByDate == null || slotsByDate.isEmpty()) { %>
        <p class="muted">This doctor has no other free slots right now.</p>
    <% } else {
           for (Map.Entry<String, List<JsonObject>> entry : slotsByDate.entrySet()) { %>
        <h2><%= Html.escape(entry.getKey()) %></h2>
        <div class="slot-list">
            <% for (JsonObject slot : entry.getValue()) { %>
            <form method="post" action="<%= contextPath %>/reschedule" style="display:inline">
                <input type="hidden" name="appointment_id" value="<%= Html.escape(appointmentId) %>">
                <input type="hidden" name="new_slot_id" value="<%= slot.get("slot_id").getAsString() %>">
                <button class="slot" type="submit" title="Move this appointment here"><%= Html.escape(slot.get("start_time").getAsString()) %></button>
            </form>
            <% } %>
        </div>
    <%     }
       } %>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
