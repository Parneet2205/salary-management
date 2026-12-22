import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { api, type Employee } from '@/lib/api'

type Props = { employee: Employee; onClose: () => void }

export function DeleteEmployeeDialog({ employee, onClose }: Props) {
  const queryClient = useQueryClient()
  const remove = useMutation({
    mutationFn: () => api.deleteEmployee(employee.id),
    onSuccess: () => toast.success(`${employee.full_name} was deleted`),
    onError: (error) => toast.error(`${employee.full_name} was not deleted. ${error.message}`),
    onSettled: () => {
      queryClient.invalidateQueries()
      onClose()
    },
  })

  return (
    <AlertDialog open onOpenChange={(open) => !open && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {employee.full_name}?</AlertDialogTitle>
          <AlertDialogDescription>
            This removes their salary record ({employee.job_title}, {employee.country}) from the
            table and every insight. It cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel size="lg">Cancel</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            size="lg"
            disabled={remove.isPending}
            onClick={(event) => {
              event.preventDefault() // keep the dialog open until the server has answered
              remove.mutate()
            }}
          >
            {remove.isPending ? 'Deleting…' : 'Delete employee'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
