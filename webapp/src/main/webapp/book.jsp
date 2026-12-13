<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="eg.edu.medibook.util.Money" %>
<%
    String pageTitle = "Confirm booking";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonObject quote = (JsonObject) request.getAttribute("quote");
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    JsonObject slot = (JsonObject) request.getAttribute("slot");
    if (quote == null || doctor == null || slot == null) {
        response.sendRedirect(contextPath + "/doctors");
        return;
    }
    double loyalty = quote.get("loyalty_discount").getAsDouble();
    boolean hasPlan = !quote.get("insurance_plan").isJsonNull();
    String planCode = hasPlan ? quote.get("insurance_plan").getAsString() : null;
%>
<p><a class="muted" href="<%= contextPath %>/slots?doctor_id=<%= doctor.get("doctor_id").getAsString() %>">&larr; Back to slots</a></p>
<h1>Booking summary</h1>

<div class="card">
    <table>
        <tbody>
        <tr>
            <th>Doctor</th>
            <td><%= Html.escape(doctor.get("name").getAsString()) %></td>
        </tr>
        <tr>
            <th>Specialty</th>
            <td><%= Html.escape(doctor.get("specialty").getAsString()) %></td>
        </tr>
        <tr>
            <th>Room</th>
            <td><%= Html.escape(doctor.get("room").getAsString()) %></td>
        </tr>
        <tr>
            <th>Date</th>
            <td><%= Html.escape(slot.get("slot_date").getAsString()) %></td>
        </tr>
        <tr>
            <th>Time</th>
            <td><%= Html.escape(slot.get("start_time").getAsString()) %></td>
        </tr>
        </tbody>
    </table>
</div>

<div class="card">
    <h2 style="margin-top:0">Price breakdown</h2>
    <table>
        <tbody>
        <tr>
            <th>Consultation fee</th>
            <td class="num"><%= Money.format(quote, "consultation_fee") %></td>
        </tr>
        <% if (loyalty > 0) { %>
        <tr>
            <th>Loyalty discount (10%)</th>
            <td class="num">- <%= Money.format(quote, "loyalty_discount") %></td>
        </tr>
        <% } else { %>
        <tr>
            <th>Loyalty discount</th>
            <td class="num muted">not applied yet</td>
        </tr>
        <% } %>
        <tr>
            <th>Insurance<% if (hasPlan) { %> (<%= Html.escape(planCode) %>)<% } %></th>
            <td class="num"><%= hasPlan ? "- " + Money.format(quote, "insurance_covered") : "no plan" %></td>
        </tr>
        <tr>
            <th>Booking fee</th>
            <td class="num"><%= Money.format(quote, "booking_fee") %></td>
        </tr>
        <tr class="total-row">
            <th>Total to pay</th>
            <td class="num"><%= Money.format(quote, "total") %></td>
        </tr>
        </tbody>
    </table>
</div>

<div class="card">
    <form method="post" action="<%= contextPath %>/confirm">
        <input type="hidden" name="doctor_id" value="<%= doctor.get("doctor_id").getAsString() %>">
        <input type="hidden" name="slot_id" value="<%= slot.get("slot_id").getAsString() %>">

        <label for="reason">Reason for the visit</label>
        <textarea id="reason" name="reason" maxlength="255" required
                  placeholder="For example: follow up on chest pain"></textarea>

        <p><button class="btn" type="submit">Confirm booking</button></p>
    </form>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
