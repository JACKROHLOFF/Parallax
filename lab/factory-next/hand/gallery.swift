// A window of charts.
// FRAMEWORKS: Charts
import SwiftUI
import Charts

struct Sale: Identifiable { let id = UUID(); let month: String; let shop: String; let amount: Double }
let sales = [Sale(month: "Jan", shop: "North", amount: 120), Sale(month: "Feb", shop: "North", amount: 180), Sale(month: "Mar", shop: "North", amount: 90), Sale(month: "Apr", shop: "North", amount: 210),
             Sale(month: "Jan", shop: "South", amount: 80), Sale(month: "Feb", shop: "South", amount: 60), Sale(month: "Mar", shop: "South", amount: 140), Sale(month: "Apr", shop: "South", amount: 100)]
let start = Calendar.current.date(from: DateComponents(year: 2026, month: 3, day: 2))!
struct Reading: Identifiable { let id: Int; var day: Date { Calendar.current.date(byAdding: .day, value: id, to: start)! }; var value: Double { 60 + 12 * sin(Double(id) / 3) + Double(id % 5) } }
let readings = (0..<30).map { Reading(id: $0) }

struct Gallery: View {
  var body: some View {
    VStack(spacing: 14) {
      HStack(spacing: 18) {
        Chart(sales) { sale in
          BarMark(x: .value("Month", sale.month), y: .value("Sales", sale.amount)).foregroundStyle(by: .value("Shop", sale.shop))
        }
        Chart(readings) { one in
          LineMark(x: .value("Day", one.day), y: .value("Pulse", one.value)).interpolationMethod(.monotone)
          AreaMark(x: .value("Day", one.day), y: .value("Pulse", one.value)).foregroundStyle(LinearGradient(colors: [.blue.opacity(0.4), .clear], startPoint: .top, endPoint: .bottom)).interpolationMethod(.monotone)
          if one.id == 12 { PointMark(x: .value("Day", one.day), y: .value("Pulse", one.value)).foregroundStyle(.red).annotation(position: .top) { Text("here").font(.caption) } }
        }
        Chart {
          ForEach(sales) { sale in SectorMark(angle: .value("Amount", sale.amount), innerRadius: .ratio(0.55), angularInset: 1.5).foregroundStyle(by: .value("Month", sale.month)) }
        }
      }
      HStack(spacing: 18) {
        Chart {
          ForEach(readings) { one in PointMark(x: .value("A", one.value), y: .value("B", Double(one.id * 37 % 101))).symbol(by: .value("Kind", one.id % 2 == 0 ? "even" : "odd")).foregroundStyle(by: .value("Kind", one.id % 2 == 0 ? "even" : "odd")) }
          RuleMark(y: .value("Limit", 75)).lineStyle(StrokeStyle(lineWidth: 1, dash: [4])).foregroundStyle(.red)
        }.chartXScale(domain: 40...80)
        Chart(sales) { sale in
          BarMark(x: .value("Sales", sale.amount), y: .value("Month", sale.month)).position(by: .value("Shop", sale.shop)).foregroundStyle(by: .value("Shop", sale.shop)).cornerRadius(3)
        }.chartForegroundStyleScale(["North": Color.teal, "South": Color.indigo])
        Chart(readings) { one in
          BarMark(x: .value("Day", one.day, unit: .day), y: .value("Pulse", one.value))
        }
        .chartXAxis { AxisMarks(values: .stride(by: .day, count: 7)) { value in AxisGridLine(); AxisTick(); AxisValueLabel(format: .dateTime.day().month()) } }
        .chartYAxis { AxisMarks(position: .leading, values: [0, 40, 80]) { value in AxisGridLine().foregroundStyle(.green); AxisValueLabel { if let n = value.as(Int.self) { Text("\(n) bpm") } } } }
        .chartYAxisLabel("Pulse")
      }
    }.padding(16).frame(width: 980, height: 520).background(Color.white)
  }
}
@main struct Main: App { var body: some Scene { WindowGroup("Charts") { Gallery() } } }
