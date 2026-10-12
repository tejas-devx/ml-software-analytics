import { Clock } from 'lucide-react'
import PageHeader from '../components/ui/PageHeader'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'

export default function PlaceholderPage({ title, description, buildStep, dependency }) {
  return (
    <>
      <PageHeader title={title} description={description} />
      <Card>
        <EmptyState
          icon={Clock}
          title="This page is not built yet"
          description={`Planned for ${buildStep}. ${dependency}`}
        />
      </Card>
    </>
  )
}