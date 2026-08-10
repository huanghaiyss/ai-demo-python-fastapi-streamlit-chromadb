from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def find_font() -> str:
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    raise FileNotFoundError("未找到可用的中文字体")


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("CN", 9)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(20 * mm, 12 * mm, "工业设备维修知识库示例文档")
    canvas.drawRightString(190 * mm, 12 * mm, f"第 {doc.page} 页")
    canvas.restoreState()


def main(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    pdfmetrics.registerFont(TTFont("CN", find_font(), subfontIndex=0))
    styles = getSampleStyleSheet()
    title = ParagraphStyle("TitleCN", parent=styles["Title"], fontName="CN", fontSize=24, leading=34, textColor=colors.HexColor("#0F3D5E"), alignment=TA_CENTER, spaceAfter=20)
    heading = ParagraphStyle("HeadingCN", parent=styles["Heading2"], fontName="CN", fontSize=15, leading=22, textColor=colors.HexColor("#126782"), spaceBefore=12, spaceAfter=8)
    body = ParagraphStyle("BodyCN", parent=styles["BodyText"], fontName="CN", fontSize=10.5, leading=18, textColor=colors.HexColor("#1F2937"), spaceAfter=7)
    warning = ParagraphStyle("WarningCN", parent=body, backColor=colors.HexColor("#FFF4E5"), borderColor=colors.HexColor("#F59E0B"), borderWidth=1, borderPadding=9, spaceBefore=8, spaceAfter=12)
    doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=20*mm, leftMargin=20*mm, topMargin=20*mm, bottomMargin=20*mm, title="螺杆空气压缩机维修指南")
    story = [
        Spacer(1, 20 * mm),
        Paragraph("螺杆空气压缩机维修指南", title),
        Paragraph("适用设备：SA-75A 型油冷螺杆空压机", ParagraphStyle("Sub", parent=body, alignment=TA_CENTER, fontSize=13, textColor=colors.HexColor("#475569"))),
        Spacer(1, 18 * mm),
        Table([["文档编号", "KM-DEMO-002"], ["版本", "V1.0"], ["用途", "RAG 功能演示"]], colWidths=[42*mm, 86*mm], style=TableStyle([("FONTNAME",(0,0),(-1,-1),"CN"),("BACKGROUND",(0,0),(0,-1),colors.HexColor("#E6F1F5")),("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#94A3B8")),("PADDING",(0,0),(-1,-1),8)])),
        PageBreak(),
        Paragraph("1. 安全要求", heading),
        Paragraph("维修前必须停机，断开主电源并执行锁定挂牌。确认系统压力降至 0 MPa，油气桶温度低于 50 摄氏度后方可拆卸管路或过滤器。", warning),
        Paragraph("2. 排气温度过高（报警值 105 摄氏度）", heading),
        Paragraph("可能原因包括环境通风不良、冷却器积尘、冷却风机反转或停转、润滑油不足、油过滤器堵塞、温控阀卡滞。先读取控制器趋势，确认温度上升与负载状态的关系。" , body),
        Paragraph("排查顺序：检查机房进排风；观察风机转向；用压缩空气从内向外清洁冷却器；停机泄压后检查油位；测量油过滤器前后压差；检查温控阀动作。完成后带载运行 30 分钟，排气温度应稳定在 75 至 95 摄氏度。", body),
        Paragraph("3. 排气压力不足", heading),
        Paragraph("检查用气量是否突增、管路是否泄漏、进气过滤器是否堵塞、进气阀是否完全打开以及最小压力阀是否卡滞。禁止通过随意提高设定压力来掩盖泄漏或供气能力不足。", body),
        Paragraph("4. 油气分离器压差高", heading),
        Paragraph("满载稳定运行时，若油分前后压差超过 0.10 MPa，应检查油气分离芯污染情况。更换前必须泄压并确认压力表归零。更换后记录运行小时数，检查回油管和止回阀，并观察排气含油量。", body),
        Paragraph("5. 维护周期", heading),
        Table([["项目","建议周期","验收要点"],["进气过滤器","每 500 小时检查","无破损，压差正常"],["冷却器","每月检查","翅片通畅，无积尘"],["润滑油","每 4000 小时或按油品报告","油位正常，无乳化"],["安全阀","每年校验","铅封完整，整定合格"]], colWidths=[38*mm,52*mm,74*mm], repeatRows=1, style=TableStyle([("FONTNAME",(0,0),(-1,-1),"CN"),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#126782")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#CBD5E1")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("PADDING",(0,0),(-1,-1),7)])),
    ]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1] / "examples" / "螺杆空压机维修指南.pdf")

