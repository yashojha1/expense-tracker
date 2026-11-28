import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";

const money = (n) => "Rs " + Math.round(n).toLocaleString("en-IN");

function displayDay(dayISO) {
  const [y, m, d] = dayISO.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/**
 * Creates and downloads a one-day PDF: KPIs on top, expense table below.
 */
export function createDailyPdfReport(report) {
  const { dayISO, summary, tableRows } = report;
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();
  const margin = 14;

  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.setTextColor(21, 32, 41);
  doc.text("Daily expense report", margin, 18);

  doc.setFont("helvetica", "normal");
  doc.setFontSize(11);
  doc.setTextColor(74, 90, 102);
  doc.text(displayDay(dayISO), margin, 26);
  doc.setFontSize(9);
  doc.text(`Generated ${new Date().toLocaleString("en-IN")} · day = today - 1`, margin, 32);

  const kpiWidth = (pageWidth - margin * 2) / 3;
  autoTable(doc, {
    startY: 38,
    theme: "grid",
    styles: {
      fontSize: 9,
      cellPadding: 3,
      textColor: [21, 32, 41],
      fillColor: [244, 248, 247],
      lineColor: [221, 228, 224],
      lineWidth: 0.2,
      valign: "top",
    },
    body: [
      [
        `Spend\n${money(summary.total)}`,
        `Transactions\n${summary.spendCount}`,
        `Average\n${money(summary.average)}`,
      ],
      [
        `Top category\n${summary.topCategory}`,
        `Needs review\n${summary.reviewCount}`,
        `Largest\n${money(summary.largest)}`,
      ],
    ],
    columnStyles: {
      0: { cellWidth: kpiWidth, fontStyle: "bold" },
      1: { cellWidth: kpiWidth, fontStyle: "bold" },
      2: { cellWidth: kpiWidth, fontStyle: "bold" },
    },
  });

  const tableStart = (doc.lastAutoTable?.finalY ?? 70) + 8;

  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(21, 32, 41);
  doc.text("Expenses", margin, tableStart);

  if (!tableRows.length) {
    doc.setFont("helvetica", "normal");
    doc.setFontSize(10);
    doc.setTextColor(106, 122, 134);
    doc.text("No expenses recorded for this day.", margin, tableStart + 8);
  } else {
    autoTable(doc, {
      startY: tableStart + 4,
      head: [["Date", "Counterparty", "Source", "Category", "Amount (Rs)"]],
      body: tableRows.map((row) => [
        row.date,
        row.counterparty,
        row.source,
        row.category,
        row.amount.toLocaleString("en-IN", { minimumFractionDigits: 2 }),
      ]),
      theme: "striped",
      styles: {
        fontSize: 8,
        cellPadding: 2,
        overflow: "linebreak",
        textColor: [21, 32, 41],
      },
      headStyles: {
        fillColor: [13, 115, 119],
        textColor: 255,
        fontStyle: "bold",
      },
      alternateRowStyles: { fillColor: [247, 250, 248] },
      columnStyles: {
        0: { cellWidth: 22 },
        1: { cellWidth: 52 },
        2: { cellWidth: 32 },
        3: { cellWidth: 42 },
        4: { cellWidth: 28, halign: "right" },
      },
      margin: { left: margin, right: margin },
    });
  }

  return doc;
}

/**
 * Downloads the PDF report for a given day.
 */
export function downloadDailyPdfReport(report) {
  const doc = createDailyPdfReport(report);
  const { dayISO } = report;
  doc.save(`expense-report-${dayISO}.pdf`);
}

export async function emailDailyPdfReport(doc, report) {
  const filename = `expense-report-${report.dayISO}.pdf`;
  const blob = doc.output("blob");
  const pdfBase64 = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1]);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });

  const response = await fetch("http://127.0.0.1:8787/api/daily-report/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filename, dayISO: report.dayISO, pdfBase64 }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Mail server returned ${response.status}`);
  return result;
}
