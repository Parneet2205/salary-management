import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { api, type AskReply } from '@/lib/api'
import { useReference } from '@/lib/useReference'

export function AskPanel() {
  const [question, setQuestion] = useState('')
  const { data: reference } = useReference()
  const ask = useMutation({ mutationFn: api.ask })

  function submit(event: FormEvent) {
    event.preventDefault()
    if (question.trim()) ask.mutate(question)
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>Ask about pay</h2>
        </CardTitle>
        <CardDescription>
          Ask by country, department or job title. Answers are calculated from the employee table.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <form onSubmit={submit} className="flex gap-2">
          <Input
            aria-label="Your question about pay"
            placeholder="For example: median salary in Germany"
            className="h-9"
            maxLength={300}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
          <Button type="submit" size="lg" className="px-4" disabled={ask.isPending}>
            Ask
          </Button>
        </form>
        <div className="flex flex-wrap gap-2">
          {reference?.example_questions.map((example) => (
            <Button
              key={example}
              variant="outline"
              size="sm"
              className="rounded-full font-normal"
              onClick={() => {
                setQuestion(example)
                ask.mutate(example)
              }}
            >
              {example}
            </Button>
          ))}
        </div>
        <div aria-live="polite">
          {ask.isError && <p>Could not get an answer. {ask.error.message}</p>}
          {ask.data && <Reply reply={ask.data} />}
        </div>
      </CardContent>
    </Card>
  )
}

function Reply({ reply }: { reply: AskReply }) {
  if (!reply.understood) {
    return (
      <div className="border-t pt-4">
        <p className="text-base font-medium">{reply.answer}</p>
        <p className="mt-1 text-muted-foreground">
          Try one of the examples above. To look up one person, use the search on the Employees
          page.
        </p>
      </div>
    )
  }

  return (
    <div className="border-t pt-4">
      <p className="text-lg font-medium text-balance">{reply.answer}</p>
      <p className="mt-1 text-muted-foreground">
        Read as: {reply.read_as}
        {reply.read_by === 'llm' && ' (interpreted by AI, calculated from the table)'}
      </p>
      {reply.table && (
        <div className="mt-3 max-h-112 overflow-y-auto rounded-lg ring-1 ring-foreground/10">
          <Table>
            <TableHeader className="bg-muted/50">
              <TableRow className="hover:bg-transparent">
                {reply.table.columns.map((column, index) => (
                  <TableHead key={column} className={cellAlignment(reply.table!.rows, index)}>
                    {column}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {reply.table.rows.map((row, rowIndex) => (
                <TableRow key={rowIndex}>
                  {row.map((cell, index) => (
                    <TableCell key={index} className={cellAlignment(reply.table!.rows, index)}>
                      {cell}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}

/** Numbers line up on the right, words on the left. The first column always holds names. */
function cellAlignment(rows: string[][], column: number) {
  const isNumeric = column > 0 && /\d$|%$/.test(rows[0][column])
  return isNumeric ? 'px-3 text-right tabular-nums' : 'px-3'
}
