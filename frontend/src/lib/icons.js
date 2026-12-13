import {
  ArrowLeft,
  Bell,
  BookOpen,
  Brain,
  ChartColumn,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CircleCheck,
  CircleHelp,
  ClipboardCheck,
  ClipboardList,
  Clock,
  CloudUpload,
  Construction,
  Download,
  Eye,
  EyeOff,
  FileChartColumn,
  FileQuestionMark,
  FileText,
  GraduationCap,
  HeartHandshake,
  Inbox,
  Info,
  KeyRound,
  LayoutDashboard,
  LoaderCircle,
  Lock,
  LogOut,
  Mail,
  Menu,
  MessageSquarePlus,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  TrendingUp,
  TriangleAlert,
  User,
  UserCog,
  Users,
  X,
} from 'lucide-react'

/**
 * Icon map. Keys are the Material Symbols names used in the Stitch export, so a design name
 * can be looked up directly. Values are Lucide components (the approved icon set, DESIGN.md:
 * outline icons with a 1.5 px stroke).
 *
 * Material name          -> Lucide
 * dashboard              -> LayoutDashboard
 * school                 -> GraduationCap
 * class                  -> BookOpen
 * fact_check             -> ClipboardCheck
 * assignment             -> ClipboardList
 * quiz                   -> FileQuestionMark
 * analytics              -> ChartColumn
 * psychology             -> Brain
 * warning                -> TriangleAlert
 * assessment             -> FileChartColumn
 * settings               -> Settings
 * (new, not in export)   interventions -> HeartHandshake, users -> UserCog
 */
export const icons = {
  dashboard: LayoutDashboard,
  school: GraduationCap,
  class: BookOpen,
  fact_check: ClipboardCheck,
  assignment: ClipboardList,
  quiz: FileQuestionMark,
  analytics: ChartColumn,
  psychology: Brain,
  warning: TriangleAlert,
  assessment: FileChartColumn,
  settings: Settings,
  notifications: Bell,
  help: CircleHelp,
  search: Search,
  download: Download,
  add: Plus,
  cloud_upload: CloudUpload,
  check_circle: CircleCheck,
  error: CircleAlert,
  trending_down: TrendingDown,
  trending_up: TrendingUp,
  visibility: Eye,
  visibility_off: EyeOff,
  menu: Menu,
  close: X,
  info: Info,
  auto_awesome: Sparkles,
  verified_user: ShieldCheck,
  chevron_left: ChevronLeft,
  chevron_right: ChevronRight,
  expand_more: ChevronDown,
  dock_to_right: PanelLeftClose,
  dock_to_left: PanelLeftOpen,
  logout: LogOut,
  person: User,
  group: Users,
  mail: Mail,
  lock: Lock,
  key: KeyRound,
  arrow_back: ArrowLeft,
  check: Check,
  inbox: Inbox,
  progress: LoaderCircle,
  description: FileText,
  add_comment: MessageSquarePlus,
  construction: Construction,
  schedule: Clock,
  interventions: HeartHandshake,
  users: UserCog,
}
